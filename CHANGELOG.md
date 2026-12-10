# Changelog

All notable original changes and extensions built on top of the upstream [TravelBrain](https://github.com/KalyanM45/TravelBrain-Multi-Agent-AI-Travel-Planner) (GPL-3.0) repository will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `b6d78aa` `feat(local-guide): add local_guide_agent with 2-search cap, weather packing fallback, and parallel wiring` — Added `src/agents/local_guide_agent.py` running in parallel from `START` (capped at 2 Tavily searches), returning 4 grounded parts and a deterministic weather-aware packing fallback when `TAVILY_API_KEY` is missing or search fails.
- `9988496` `feat(api,ui): expose local_guide in runner, /api/travel, and frontend UI` — Exposed `local_guide` in `run_travel_agent()`, `/api/travel`, and `frontend/static/js/app.js`.
- `e4cf326` `test(local-guide): add pytest tests for 4-part guide, packing fallback, and labels` — Added `tests/test_local_guide.py` (`47` passed in `16.28s`, `79%` total coverage, `98%` on `local_guide_agent.py`).
- `522e605` `docs: document History & Stories in README.md, CHANGELOG.md, and docs/12_history_agent.md` — Documented History & Stories design, tests, and interview Q&A.
- `05d4e45` `feat(history): add history_agent with grounded paraphrased stories and parallel graph wiring` — Added `src/agents/history_agent.py` running in parallel from `START`, preferring authoritative sources, paraphrasing stories, labeling `"documented"` vs `"legend / local tradition"`, and degrading gracefully when `TAVILY_API_KEY` is missing or search is empty.
- `075e748` `feat(api,ui): expose history_stories in runner, /api/travel, and frontend UI` — Exposed `history_stories` in `run_travel_agent()`, `/api/travel`, and `frontend/static/js/app.js`.
- `6da3e2d` `test(history): add pytest tests for grounding, conflicting sources, missing key, and labels` — Added `tests/test_history_agent.py` (`41` passed in `9.66s`, `78%` total coverage, `97%` on `history_agent.py`).
- `472a071` `docs: document Hidden Gems in README.md, CHANGELOG.md, and docs/11_hidden_gems.md` — Documented Hidden Gems design, tests, and interview Q&A.
- `65aa73c` `feat(hidden-gems): add hidden_gems_agent with Tavily grounding and parallel graph wiring` — Added `src/agents/hidden_gems_agent.py` running in parallel from `START`, grounded in Tavily MCP search results with `"from search"` labels and fallback when `TAVILY_API_KEY` is missing or search is empty.
- `0090639` `feat(api,ui): expose hidden_gems in runner, /api/travel, and frontend UI` — Exposed `hidden_gems` in `run_travel_agent()`, `/api/travel`, and `frontend/static/js/app.js`.
- `a11cd05` `test(hidden-gems): add pytest tests for grounding, missing key, empty search, and format` — Added `tests/test_hidden_gems.py` (`35` passed in `2.02s`, `75%` total coverage, `97%` on `hidden_gems_agent.py`).
- `68d3ed8` `feat(checkpointer): add BoundedMemorySaver fallback when DATABASE_URL is unset` — Subclassed LangGraph `MemorySaver` as `BoundedMemorySaver(max_threads=100)` with thread-safe `OrderedDict` LRU eviction, and removed the hard `DATABASE_URL` requirement from `get_travel_graph()` and `run_travel_agent()`.
- `007558d` `feat(config): make DATABASE_URL optional for ready=true and expose storage_mode` — Made `GROQ_API_KEY` the sole required key for `ready=true` and added `"storage_mode"` (`"memory"` or `"postgres"`) to `/health` and `/api/config`.
- `5fdbbbb` `test(checkpointer): add pytest tests for MemorySaver fallback, LRU cap, and storage_mode` — Added `tests/test_checkpointer.py` and `storage_mode` endpoint tests (`30` passed in `1.46s`, `74%` total coverage).
- `63ffcaf` `docs(changelog): record my-features commits and verified metrics` — Recorded Feature 1–3 commits in `CHANGELOG.md`.
- `59c6dca` `feat(graph): parallelize flight, hotel, and weather agents with error handling and llm_calls fixes` — Parallelized the 3 data-gathering agents from `START` with a barrier join before `itinerary_agent`, added `operator.add` reducer on `llm_calls`, and fixed `try/except` and `llm_calls` accounting in `flight_agent`, `hotel_agent`, and `weather_agent`.
- `59e4f6a` `feat(budget): add budget_agent with estimated_cost state and max 2 retry loop` — Added `src/agents/budget_agent.py`, `estimated_cost`/`budget_limit`/`budget_retries`/`within_budget`/`budget_feedback` state fields, and a conditional retry loop back to `itinerary_agent` capped at 2 retries.
- `62559df` `test: add pytest suite with mocked LLM and MCP tools plus coverage config` — Added `tests/` (`25` unit & integration tests with mocked `ChatGroq` and MCP tools, `100%` pass rate, `71%` coverage).
- `05652ff` `chore: baseline upstream TravelBrain with mentor docs and attribution` — Added `docs/01_overview.md` through `docs/08_test_report.md`, upstream attribution in `README.md`, and `CHANGELOG.md`.
