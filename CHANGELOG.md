# Changelog

All notable original changes and extensions built on top of the upstream [TravelBrain](https://github.com/KalyanM45/TravelBrain-Multi-Agent-AI-Travel-Planner) (GPL-3.0) repository will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `59c6dca` `feat(graph): parallelize flight, hotel, and weather agents with error handling and llm_calls fixes` — Parallelized the 3 data-gathering agents from `START` with a barrier join before `itinerary_agent`, added `operator.add` reducer on `llm_calls`, and fixed `try/except` and `llm_calls` accounting in `flight_agent`, `hotel_agent`, and `weather_agent`.
- `59e4f6a` `feat(budget): add budget_agent with estimated_cost state and max 2 retry loop` — Added `src/agents/budget_agent.py`, `estimated_cost`/`budget_limit`/`budget_retries`/`within_budget`/`budget_feedback` state fields, and a conditional retry loop back to `itinerary_agent` capped at 2 retries.
- `62559df` `test: add pytest suite with mocked LLM and MCP tools plus coverage config` — Added `tests/` (`25` unit & integration tests with mocked `ChatGroq` and MCP tools, `100%` pass rate, `71%` coverage).
- `05652ff` `chore: baseline upstream TravelBrain with mentor docs and attribution` — Added `docs/01_overview.md` through `docs/08_test_report.md`, upstream attribution in `README.md`, and `CHANGELOG.md`.
