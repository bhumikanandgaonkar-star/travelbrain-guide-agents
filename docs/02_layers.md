# 2. Pipeline Layers Breakdown

Because **TravelBrain** is an LLM + MCP multi-agent orchestration system (not a traditional supervised ML training pipeline), some ML-specific stages like "training" or "feature extraction" do not exist in the codebase. Below is an honest mapping of every stage in the prompt to what actually exists in this repository.

---

## 1. Data Loading (Live API / MCP Tool Retrieval)

- **What it does:** Fetches live external travel data (airports, airlines, hotel web search results, current weather, and 5-step weather forecasts) on demand when a user submits a trip request. There is no static local dataset (`.csv`, `.json`, `.parquet`) in the repository.
- **Why it exists:** LLMs have knowledge cutoffs and cannot see live weather or current hotel listings. Grounding prompts with external APIs keeps recommendations current.
- **Input & Output shapes:**
  - AviationStack: Input = no args (`{}`). Output = stringified JSON/list of airports and airlines from `aviationstack-mcp`.
  - Tavily: Input = `{"query": "Best hotels for <user_query>"}` (`str`). Output = search result payload (`str` or `dict`/`list`, returned as JSON-round-tripped value).
  - OpenWeatherMap (`weather_server.py`): Input = `{"city": "<destination>"}` (`str`). Output = `dict` with keys `city`, `temperature_c`, `feels_like_c`, `humidity`, `condition`, `wind_speed` (`get_current_weather`), or `{"city": city, "forecast": [...]}` with up to 5 entries (`get_forecast`).
- **Implemented in:**
  - `src/mcp_servers/config.py:48-112` (`REMOTE_SERVERS`, `LOCAL_SERVERS`, `load_tools`)
  - `src/mcp_servers/local.py:81-93, 127-142` (`aviation_mcp_call`, `weather_mcp_search`, `forecast_mcp_search`)
  - `src/mcp_servers/remote.py:34-40` (`tavily_mcp_search`)
  - `src/mcp_servers/weather_server.py:14-78` (`get_current_weather`, `get_forecast`)
- **What breaks if removed:** The agents would have no external tools—flight, hotel, and weather data would fail or fall back to error strings (e.g., `flight_agent.py:41-42` catches exceptions and sets `"Flight information unavailable: ..."`), while `hotel_agent` and `weather_agent` would raise unhandled exceptions and return HTTP `500`.

---

## 2. Cleaning & Truncation

- **What it does:**
  1. Strips whitespace from user input (`app.py:191`) and destination extraction output (`src/agents/destination.py:20`).
  2. Normalizes PostgreSQL URLs to append `sslmode=require` if missing (`src/config/settings.py:125-132`).
  3. Truncates large airport and airline payloads to a character budget (`AIRPORT_DATA_CHAR_LIMIT=3000`, `AIRLINE_DATA_CHAR_LIMIT=3000`) before injecting them into the LLM prompt (`src/utils/async_utils.py:26-29`, `src/agents/flight_agent.py:30-31`).
  4. Extracts only the first 5 forecast entries and a subset of weather fields in `src/mcp_servers/weather_server.py:31-38, 65-78`.
  5. Escapes HTML characters in the frontend Markdown renderer (`frontend/static/js/markdown.js:10-17`) to prevent XSS from LLM output.
- **Why it exists:** Raw API responses (especially airport/airline lists) can overflow the LLM's context window or hit Groq token limits, and raw LLM output could contain unsafe HTML.
- **Input & Output shapes:**
  - `truncate(value, limit)`: Input = `Any` + `int` (`3000`). Output = `str` of length `<= 3000`.
  - `get_forecast`: Input = raw OpenWeather JSON list. Output = `dict` with `"forecast"` list of length `<= 5`.
- **Implemented in:**
  - `src/utils/async_utils.py:26-29` (`truncate`)
  - `src/agents/flight_agent.py:30-31`
  - `src/mcp_servers/weather_server.py:31-38, 65-78`
  - `src/config/settings.py:125-132` (`normalize_database_url`)
  - `frontend/static/js/markdown.js:10-17` (`escapeHtml`)
- **What breaks if removed:** Without `truncate()`, `flight_agent` can exceed Groq's prompt token limit and fail with an API error. Without `normalize_database_url()`, managed Postgres providers like Render may reject non-SSL connections. Without `escapeHtml()`, malicious or malformed `<script>` tags in LLM text could execute in the browser.

---

## 3. Preprocessing / State & Prompt Formatting

- **What it does:** Wraps the raw user query into a LangGraph `TravelState` dictionary (`initial_state`) and formats string prompt templates (`FLIGHT_AGENT_PROMPT`, `DESTINATION_EXTRACTION_PROMPT`, `ITINERARY_AGENT_PROMPT`, `FINAL_AGENT_PROMPT`) with intermediate state fields.
- **Why it exists:** LangGraph nodes communicate exclusively through a shared typed state (`TravelState`), and `ChatGroq` expects formatted `SystemMessage` / `HumanMessage` objects or prompt strings.
- **Input & Output shapes:**
  - `initial_state(user_query: str)` -> `TravelState` dict with 7 keys: `messages` (`list[AnyMessage]` of length 1), `user_query` (`str`), `flight_results` (`""`), `hotel_results` (`""`), `weather_results` (`""`), `itinerary` (`""`), `llm_calls` (`0`).
- **Implemented in:**
  - `src/graph/state.py:9-32` (`TravelState`, `initial_state`)
  - `src/agents/prompts.py:1-110` (all prompt templates)
- **What breaks if removed:** LangGraph cannot pass structured fields (`flight_results`, `hotel_results`, etc.) between nodes, and the LLM would receive unformatted raw data without instructions.

---

## 4. Feature Extraction

- **Does not exist in this codebase.** There is no TF-IDF, bag-of-words, word embedding, or tabular feature engineering. Text is passed directly as natural-language prompts to a pre-trained LLM (`ChatGroq`), which performs its own internal tokenization on Groq's servers.
- **Closest equivalent:** `extract_destination(query)` (`src/agents/destination.py:9-20`) uses an LLM call to extract a single structured entity (the destination city/country name) from the free-form `user_query` so OpenWeatherMap can be queried by city name. If removed, `weather_agent` (`src/agents/weather_agent.py:13`) would send the entire sentence (e.g., `"Plan a 10 day Europe trip..."`) to OpenWeatherMap and get a `404 city not found` error.

---

## 5. Model (LLM Inference Client)

- **What it does:** Provides a cached `ChatGroq` chat model instance configured with `GROQ_MODEL` (default `"openai/gpt-oss-20b"`) and the active `GROQ_API_KEY`.
- **Why it exists:** Centralizes LLM instantiation and reuses one client per `(model, api_key)` pair (`@lru_cache(maxsize=8)`).
- **Input & Output shapes:**
  - Input: `str` prompt or `list[BaseMessage]` (`SystemMessage`, `HumanMessage`).
  - Output: LangChain `AIMessage` whose `.content` is a `str`.
- **Implemented in:**
  - `src/clients/llm.py:11-24` (`_build_llm`, `get_llm`)
  - `src/config/settings.py:48` (`GROQ_MODEL`)
- **What breaks if removed:** `destination.py`, `flight_agent.py`, `itinerary_agent.py`, and `final_agent.py` cannot call an LLM and will raise `ImportError` / `NameError`.

---

## 6. Training

- **Does not exist in this codebase.** TravelBrain uses zero-shot / prompt-based inference against a pre-trained model hosted on Groq. There is no `fit()`, no gradient descent, no dataset split, and no model weights saved locally.

---

## 7. Evaluation

- **Automated / Offline Evaluation:** **Does not exist in this codebase.** There are no test suites, accuracy/F1 metrics, BLEU/ROUGE scores, or evaluation result files in the repository.
- **Operational / Runtime Diagnostics (closest equivalent):**
  - `check_groq_api_key` and `check_database_url` (`src/api/validation.py:18-54`) validate credentials before saving settings.
  - `GET /health` (`app.py:253-266`) reports readiness, missing keys, and Redis cache status.
  - `check_servers` (`src/mcp_servers/diagnostics.py:11-44`) verifies that each MCP server connects and exposes its expected tools.
  - `llm_calls` counter (`src/utils/async_utils.py:20-23`) tracks how many agent steps ran (though note `hotel_agent.py:21` increments `llm_calls` even without calling the LLM, while `weather_agent.py` does not increment it even though `extract_destination` may call the LLM on a cache miss).

---

## 8. Inference & UI

- **What it does:**
  1. **Backend Orchestration:** `run_travel_agent()` (`src/graph/runner.py:10-39`) runs the compiled 5-node LangGraph workflow with PostgreSQL checkpointing (`src/clients/checkpointer.py:22-35`) and returns `{thread_id, answer, flight_results, hotel_results, weather_results, itinerary, llm_calls}`.
  2. **HTTP API:** `POST /api/travel` (`app.py:186-242`) exposes this over JSON, plus `/api/config` (`app.py:116-180`) for session-based API key management.
  3. **Frontend UI:** `frontend/templates/index.html` + `frontend/static/js/app.js` + `frontend/static/js/markdown.js` provide a chat interface, a structured trip-builder form, an estimated 55-second progress bar (`app.js:52-60`), tabbed result views (**Plan**, **Itinerary**, **Flights**, **Hotels**, **Weather**), and Markdown export/print.
- **Implemented in:**
  - `src/graph/graph.py:17-51` (`build_graph`, `get_travel_graph`)
  - `src/graph/runner.py:10-39` (`run_travel_agent`)
  - `app.py:103-266` (FastAPI routes)
  - `frontend/static/js/app.js` & `frontend/static/js/markdown.js`
- **What breaks if removed:** Removing `graph.py` or `runner.py` removes the entire multi-agent orchestration. Removing `app.py` removes the web API (leaving only CLI execution via `python -m src.graph.runner`). Removing `frontend/` leaves only a headless JSON API.
