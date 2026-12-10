# 11. Hidden Gems Feature

## 1. Design Decision

The goal was to recommend **3 to 5 lesser-known local spots** suited to the user's budget and trip length **without hallucinating places or URLs**.

- **Parallel execution:** `hidden_gems_agent` runs from `START` in parallel with `flight_agent`, `hotel_agent`, and `weather_agent`, joining at `itinerary_agent` (`src/graph/graph.py`), so it adds minimal wall-clock latency.
- **Search-only grounding:** `hidden_gems_agent` queries the existing remote Tavily MCP tool (`tavily_mcp_search`) first, truncates the payload to `5000` characters (`HIDDEN_GEMS_SEARCH_CHAR_LIMIT`), and instructs `ChatGroq` (`HIDDEN_GEMS_AGENT_PROMPT`) to select **only** places and URLs present in the search results, marking each as `"from search"` with its name, why it is special, rough locality, best time to visit, and source URL.
- **Fail-safe degradation (never invent):** If `TAVILY_API_KEY` is missing or `tavily_mcp_search` returns empty/unusable output or raises an exception, `hidden_gems_agent` returns `"Hidden gems unavailable: ..."` with `llm_calls=0` and **never calls the LLM**, letting the rest of the trip succeed.
- **Itinerary & UI integration:** `itinerary_agent` places 1–2 grounded gems into the day-by-day plan, `final_agent` includes a `5. Hidden Gems (from search)` section, `POST /api/travel` returns `hidden_gems`, and `frontend/static/js/app.js` renders a dedicated `"Hidden Gems (from search)"` block.

---

## 2. Files Changed

- `src/agents/hidden_gems_agent.py` (new) — Tavily MCP search + grounded LLM selection + missing-key/empty-search guards.
- `src/agents/prompts.py` — Added `HIDDEN_GEMS_SEARCH_QUERY`, `HIDDEN_GEMS_SYSTEM_PROMPT`, `HIDDEN_GEMS_AGENT_PROMPT`, and updated `ITINERARY_AGENT_PROMPT` & `FINAL_AGENT_PROMPT`.
- `src/graph/state.py` — Added `hidden_gems: str` to `TravelState` and `initial_state()`.
- `src/graph/graph.py` — Wired `hidden_gems_agent` in parallel from `START` into `itinerary_agent`.
- `src/agents/itinerary_agent.py` & `src/agents/final_agent.py` — Passed `hidden_gems` into prompt formatting.
- `src/graph/runner.py` & `app.py` — Exposed `hidden_gems` in `run_travel_agent()` and `POST /api/travel`.
- `frontend/static/js/app.js` — Added `"Finding hidden gems"` phase and `"Hidden Gems (from search)"` card section.
- `tests/test_hidden_gems.py` (new) & `tests/test_api.py` — Added mocked unit and full-graph tests.

---

## 3. Results

### Automated Mocked Tests (`uv run pytest --cov=src --cov=app --cov-report=term-missing -v`)
- **Result:** `35 passed in 2.02s` (`100%` pass rate)
- **Total coverage:** `75%` across `app.py` and `src/` (`src/agents/hidden_gems_agent.py`: `97%`)

### Live 5-Destination Run (Goa, Jaipur, Manali, Kochi, Tokyo)
- **Status:** **Skipped**
- **Reason:** No `.env` file is present (`Test-Path .env` -> `False`), so `GROQ_API_KEY` and `TAVILY_API_KEY` are not configured. No live numbers were invented.

---

## 4. Interview Q&A (3 Questions)

1. **How do you prevent the Hidden Gems agent from hallucinating fake places?**
   **Answer:** First, it gates on `settings.TAVILY_API_KEY` and `_is_usable_search_result()`—if the key is missing or search returns empty/`[]`, it returns `"Hidden gems unavailable"` and never invokes the LLM. Second, the prompt restricts the LLM to pick only from the provided `search_results` and include the exact source URL and `"from search"` tag.

2. **Does adding another agent slow down the planner?**
   **Answer:** Barely, because `hidden_gems_agent` fans out from `START` in parallel with `flight_agent`, `hotel_agent`, and `weather_agent` in LangGraph (`src/graph/graph.py`) and joins at `itinerary_agent`. Its latency overlaps with the other three parallel nodes.

3. **What happens if Tavily is down or rate-limited during a user's request?**
   **Answer:** `hidden_gems_agent` wraps `tavily_mcp_search` in `try/except`, returns `"Hidden gems unavailable: <error>"` with `llm_calls=0`, and lets `itinerary_agent` and `final_agent` finish the rest of the trip normally.
