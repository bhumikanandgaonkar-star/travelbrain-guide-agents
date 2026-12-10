# 4. Modelling

> **Honest Code-Mentor Check:** TravelBrain does **not** train, fine-tune, or evaluate any local machine learning models. There are no training loops, loss functions, train/test splits, or evaluation result files in this repository. Instead, it orchestrates **zero-shot LLM inference** using a single hosted model via Groq (`ChatGroq`) alongside deterministic MCP API calls.

---

## Model Used in the Code

### 1. Groq-Hosted Chat LLM (`ChatGroq`)
- **Where it is defined:** `src/clients/llm.py:11-24` (`_build_llm`, `get_llm`)
- **Model identifier:** `GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")` (`src/config/settings.py:48`)
- **Where it is called:**
  1. `src/agents/destination.py:18` — extracts the destination city/country from `user_query` (Redis-cached for 24h).
  2. `src/agents/flight_agent.py:34-37` — turns truncated AviationStack airport/airline JSON + user query into 7 flight-guidance points.
  3. `src/agents/itinerary_agent.py:19-22` — synthesizes `flight_results`, `hotel_results`, and `weather_results` into a day-by-day itinerary.
  4. `src/agents/final_agent.py:20-23` — formats all previous outputs into a 7-section Markdown travel plan.

---

## How It Learns & Loss Function

- **In this codebase:** **Not applicable (`unsure` of exact upstream pre-training recipe).** Your code does not train or update model weights; it only calls `get_llm().invoke(...)` for inference.
- **At a high level (general LLM background):** Pre-trained autoregressive transformer language models are trained upstream on large text corpora using **cross-entropy loss (next-token prediction)**, and typically aligned with instruction tuning / preference optimization—none of which happens inside TravelBrain.

---

## Key Hyperparameters & Why

In `src/clients/llm.py:13`:
```python
ChatGroq(model=model, api_key=api_key)
```
- **Explicitly set in code:**
  - `model`: defaults to `"openai/gpt-oss-20b"` (`src/config/settings.py:48`), configurable via `.env` so retired Groq models can be swapped without editing code (`README.md:162-171`).
  - `api_key`: resolved per browser session or `.env` via `resolve_groq_api_key()` (`src/config/session.py:65-66`).
- **Implicit defaults:** No `temperature`, `max_tokens`, `top_p`, or `timeout` are passed to `ChatGroq(...)` in `src/clients/llm.py:13`, so `langchain-groq` uses its library defaults.
- **Prompt/Context budget hyperparameters:**
  - `AIRPORT_DATA_CHAR_LIMIT = 3000` (`src/config/settings.py:55`)
  - `AIRLINE_DATA_CHAR_LIMIT = 3000` (`src/config/settings.py:56`)
  - These prevent AviationStack's raw JSON from blowing up the prompt token budget (`src/utils/async_utils.py:26-29`).

---

## How It Is Evaluated

- **Automated evaluation / metrics:** **None in the repository.** There are no unit tests, evaluation scripts, benchmark datasets, or result files (`.csv`, `.json`, `.log`) in the workspace.
- **Model comparison:** **Not applicable.** Only one LLM (`GROQ_MODEL`) is configured at a time; there are no real result files to compare models against.
- **Runtime observability:** The only tracked execution metric in `TravelState` is `llm_calls` (`src/graph/state.py:15`), which is returned by `POST /api/travel` (`app.py:217`). Note: `hotel_agent.py:21` increments `llm_calls` even though it only calls Tavily MCP (no LLM), while `weather_agent.py` does not increment `llm_calls` even though `extract_destination` calls the LLM on a Redis cache miss.

---

## Weaknesses & Failure Modes (Observed in Code)

1. **No Live Flight Pricing:** `flight_agent` only calls `list_airports` and `list_airlines` (`src/agents/flight_agent.py:22-23`), not live ticket-price endpoints. The LLM has to *estimate* airfare ranges (`src/agents/prompts.py:23, 85`), which can be inaccurate or hallucinated.
2. **Blind Character Truncation:** `truncate(airports, 3000)` (`src/agents/flight_agent.py:30-31`) slices raw stringified data at 3000 characters without filtering by destination, so relevant airports/airlines may be cut off.
3. **Sequential Execution Latency:** `src/graph/graph.py:28-33` runs `flight_agent -> hotel_agent -> weather_agent -> itinerary_agent -> final_agent` strictly in series, even though the first three only depend on `user_query` and could run in parallel. This is why plans take 30–90 seconds (`README.md:127`).
4. **Inconsistent Error Handling Across Agents:** `flight_agent.py:41-42` catches exceptions and degrades gracefully (`"Flight information unavailable: ..."`), whereas `hotel_agent.py`, `weather_agent.py`, `itinerary_agent.py`, and `final_agent.py` have no `try/except`—any MCP or Groq hiccup fails the whole request with HTTP `500`.
5. **Weather Forecast Horizon Mismatch:** `weather_server.py:65` returns only `data["list"][:5]` (5 × 3-hour intervals = ~15 hours of OpenWeatherMap 5-day forecast) regardless of whether the user asked for a trip next month or in July.
6. **Follow-up Conversation Caveat:** `run_travel_agent` (`src/graph/runner.py:24-27`) passes `initial_state(user_input)` on every call, which resets `flight_results`, `hotel_results`, `weather_results`, and `itinerary` to `""` even when reusing a `thread_id`, while `messages` is appended via `operator.add`.
