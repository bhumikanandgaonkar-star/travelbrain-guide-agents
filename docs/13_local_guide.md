# 13. Local Guide Feature

## 1. Design Decision

The goal was to give travelers a respectful, practical **4-part Local Guide** (culture & etiquette, best time to visit, festivals & events, and a 5-category packing list) while protecting free-tier search limits and never inventing customs or festival dates.

- **Parallel execution & 2-search cap:** `local_guide_agent` (`src/agents/local_guide_agent.py`) runs from `START` in parallel with `flight_agent`, `hotel_agent`, `weather_agent`, `hidden_gems_agent`, and `history_agent`, joining all six into `itinerary_agent` (`src/graph/graph.py`). It issues **at most 2 Tavily MCP searches** per trip (`LOCAL_GUIDE_CULTURE_QUERY` and `LOCAL_GUIDE_FESTIVALS_QUERY`).
- **Four structured parts & grounding:** `LOCAL_GUIDE_AGENT_PROMPT` instructs the LLM to output:
  - **a. Culture & Etiquette** (3–5 practical points with source URLs)
  - **b. Best Time to Visit** (peak/shoulder/off-season + `good`/`average`/`poor` fit for the user's dates + source URL)
  - **c. Festivals & Events** (up to 4 festivals, explicitly writing `"dates vary each year, verify before booking"` unless this year's dates are in the source + source URL)
  - **d. What to Carry** (grouped into Clothing, Documents, Health and Safety, Electronics, and Local Specifics)
  - Every point is tagged `"from search"` or `"general travel advice"`, paraphrased fully (`< 15` word quotes), and avoids stereotypes.
- **Deterministic weather-packing fallback:** If `TAVILY_API_KEY` is missing, search is empty, or Tavily errors, `local_guide_agent` returns `"Local guide unavailable: ..."` with `llm_calls=0` and **never calls the LLM**, but still calls `build_basic_packing_list()` to produce a 5-category packing list from weather/query cues labeled `"general advice, not from search"`.
- **Itinerary & UI integration:** `itinerary_agent` avoids festival closures and mentions etiquette near religious sites; `final_agent` includes a `7. Local Guide` section; `POST /api/travel` returns `local_guide`; and `frontend/static/js/app.js` adds `"Preparing local guide"` to `PHASES` and renders a `"Local Guide"` section.

---

## 2. Files Changed

- `src/agents/local_guide_agent.py` (new) — 2-search Tavily lookup, `build_basic_packing_list()` fallback, and grounded LLM synthesis.
- `src/agents/prompts.py` — Added `LOCAL_GUIDE_*` queries/prompts and updated `ITINERARY_AGENT_PROMPT` & `FINAL_AGENT_PROMPT`.
- `src/graph/state.py` — Added `local_guide: str` to `TravelState` and `initial_state()`.
- `src/graph/graph.py` — Wired `local_guide_agent` in parallel from `START` into `itinerary_agent`.
- `src/agents/itinerary_agent.py` & `src/agents/final_agent.py` — Passed `local_guide` into prompt formatting.
- `src/graph/runner.py` & `app.py` — Exposed `local_guide` in `run_travel_agent()` and `POST /api/travel`.
- `frontend/static/js/app.js` — Added `"Preparing local guide"` progress phase and `"Local Guide"` card section.
- `tests/test_local_guide.py` (new) & `tests/test_api.py` — Added mocked unit and full-graph tests.

---

## 3. Results

### Automated Mocked Tests (`uv run pytest --cov=src --cov=app --cov-report=term-missing -v`)
- **Result:** `47 passed in 16.28s` (`100%` pass rate)
- **Total coverage:** `79%` across `app.py` and `src/` (`src/agents/local_guide_agent.py`: `98%`)

### Live 5-Destination Run (Jaipur, Kyoto, Cairo, Reykjavik, Bali)
- **Status:** **Skipped**
- **Reason:** No `.env` file is present (`Test-Path .env` -> `False`), so `GROQ_API_KEY` and `TAVILY_API_KEY` are not configured. No live numbers were invented.

---

## 4. Interview Q&A (3 Questions)

1. **Why cap `local_guide_agent` at 2 Tavily searches instead of searching per subsection?**
   **Answer:** Free-tier search APIs have strict monthly/rate limits and latency costs. Grouping culture + season into one query and festivals into a second query keeps external calls to at most 2 per trip while still grounding all three search-backed sections.

2. **How does the fallback still give a useful packing list when Tavily is unavailable?**
   **Answer:** `build_basic_packing_list()` is pure deterministic Python that inspects weather keywords (`rain`, `monsoon`, `cold`, `snow`, `5C`/`10C`) and outputs the 5-group packing list labeled `"general advice, not from search"`, with `llm_calls=0`.

3. **How do you prevent the LLM from hallucinating exact festival dates?**
   **Answer:** `LOCAL_GUIDE_AGENT_PROMPT` explicitly forbids stating exact dates unless this year's dates appear in the retrieved source, requiring `"dates vary each year, verify before booking"` otherwise—and `tests/test_local_guide.py` asserts this behavior.
