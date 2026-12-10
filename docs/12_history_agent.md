# 12. History & Stories Feature

## 1. Design Decision

The goal was to enrich each trip with **2 to 4 notable landmarks' history**—written in our own words, grounded in reliable sources, and clearly separating verified history from folklore.

- **Parallel execution:** `history_agent` (`src/agents/history_agent.py`) runs from `START` in parallel with `flight_agent`, `hotel_agent`, `weather_agent`, and `hidden_gems_agent`, joining all five into `itinerary_agent` (`src/graph/graph.py`).
- **Source-preference & paraphrasing:** `HISTORY_SEARCH_QUERY` targets encyclopedias, official tourism/heritage sites, and museums (`HISTORY_SYSTEM_PROMPT`). The LLM must paraphrase every 3–4 sentence story in its own words, keep any direct quote under 15 words with its source, note conflicting sources, and include an approximate era, a "did you know" fact, and exact source URL(s).
- **Fact vs. legend labeling:** Each place is tagged as either `"documented"` (supported by a source) or `"legend / local tradition"` (folklore, disputed, or unverified).
- **No-hallucination guard:** If `TAVILY_API_KEY` is missing, search returns empty/`[]`, or Tavily raises an exception, `history_agent` returns `"History & stories unavailable: ..."` with `llm_calls=0` and **never calls the LLM**.
- **Itinerary & UI integration:** `itinerary_agent` suggests visiting historical places at a sensible time of day, `final_agent` adds a `6. History & Stories` section, `POST /api/travel` returns `history_stories`, and `frontend/static/js/app.js` renders a `"History & Stories"` section.

---

## 2. Files Changed

- `src/agents/history_agent.py` (new) — Tavily MCP search + grounded, paraphrased LLM synthesis + missing-key/empty-search guards.
- `src/agents/prompts.py` — Added `HISTORY_SEARCH_QUERY`, `HISTORY_SYSTEM_PROMPT`, `HISTORY_AGENT_PROMPT`, and updated `ITINERARY_AGENT_PROMPT` & `FINAL_AGENT_PROMPT`.
- `src/graph/state.py` — Added `history_stories: str` to `TravelState` and `initial_state()`.
- `src/graph/graph.py` — Wired `history_agent` in parallel from `START` into `itinerary_agent`.
- `src/agents/itinerary_agent.py` & `src/agents/final_agent.py` — Passed `history_stories` into prompt formatting.
- `src/graph/runner.py` & `app.py` — Exposed `history_stories` in `run_travel_agent()` and `POST /api/travel`.
- `frontend/static/js/app.js` — Added `"Researching history & stories"` phase and `"History & Stories"` card section.
- `tests/test_history_agent.py` (new) & `tests/test_api.py` — Added mocked unit and full-graph tests.

---

## 3. Results

### Automated Mocked Tests (`uv run pytest --cov=src --cov=app --cov-report=term-missing -v`)
- **Result:** `41 passed in 9.66s` (`100%` pass rate)
- **Total coverage:** `78%` across `app.py` and `src/` (`src/agents/history_agent.py`: `97%`)

### Live 5-Destination Run (Jaipur, Rome, Kyoto, Cairo, Hampi)
- **Status:** **Skipped**
- **Reason:** No `.env` file is present (`Test-Path .env` -> `False`), so `GROQ_API_KEY` and `TAVILY_API_KEY` are not configured. No live numbers were invented.

---

## 4. Interview Q&A (3 Questions)

1. **How do you prevent copyright copying and historical hallucinations in `history_agent`?**
   **Answer:** It gates on `TAVILY_API_KEY` and `_is_usable_search_result()` before calling the LLM—if search is empty or missing, it returns `"History & stories unavailable"` instead of guessing. The prompt instructs the LLM to paraphrase fully in 3–4 sentences, keep any direct quote under 15 words with its source, and cite exact source URLs.

2. **Why distinguish `"documented"` from `"legend / local tradition"`?**
   **Answer:** Travel destinations often mix verified dates with local folklore (like haunted-fort stories or unverified myths). Labeling each entry lets users enjoy local legends without mistaking them for documented historical fact.

3. **How do you handle conflicting historical sources?**
   **Answer:** `HISTORY_AGENT_PROMPT` explicitly instructs the LLM to state the conflict rather than picking one side silently, and we verify that behavior in `tests/test_history_agent.py::test_history_agent_conflicting_sources`.
