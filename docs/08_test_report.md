# 8. Test Report

Tested locally on Windows with `uv 0.13.9` and CPython `3.11.18`, without modifying any source code. No `.env` file was present in the project root (`Test-Path .env` -> `False`), so live external API/database tests could not execute and are marked **skipped**.

| Test | Result | Notes |
|---|---|---|
| Dependency installation (`uv sync`) | **pass** | `uv 0.13.9` downloaded CPython 3.11.18, created `.venv`, and installed 79 packages in 1m9s (exit code `0`, no errors). |
| Automated test suite (`*test*.py`) | **skipped** | No test suite or `*test*.py` files exist in the repository. |
| App boot (`uv run python app.py`) | **pass** | Server started cleanly at `http://127.0.0.1:8000` (`Application startup complete`). |
| `GET /health` | **pass** | Returned `200 OK` in `114.8 ms` with `status: "ok"`, `ready: false`, `missing: ["GROQ_API_KEY", "DATABASE_URL"]`, and `cache.enabled: false`. |
| `GET /` (frontend HTML) | **pass** | Returned `200 OK` in `20.7 ms` serving `frontend/templates/index.html`. |
| `GET /api/config` | **pass** | Returned `200 OK` in `7.9 ms` reporting unconfigured `GROQ_API_KEY` and `DATABASE_URL`. |
| Failure case: empty input (`POST /api/travel` with `{"message": "   "}`) | **pass** | Returned `400 Bad Request` in `7.9 ms`: `{"success":false,"error":"Message cannot be empty."}`. |
| Failure case: missing API keys (`POST /api/travel` with `"Mumbai to Goa, 3 days, budget 30000 INR"`) | **pass** | Returned `428 Precondition Required` in `6.5 ms`: `{"success":false,"error":"Missing credentials: GROQ_API_KEY, DATABASE_URL. ...","missing":["GROQ_API_KEY","DATABASE_URL"]}`. |
| Sample end-to-end `/api/travel` plan (Mumbai to Goa, 3 days, 30000 INR) | **skipped** | Blocked before graph execution by missing `GROQ_API_KEY` and `DATABASE_URL` in `.env` (returned `428`). |
| Confirm all 5 agents ran (`flight`, `hotel`, `weather`, `itinerary`, `final`) | **skipped** | Blocked because `run_travel_agent()` raises `MissingCredentialsError` before invoking the LangGraph workflow. |
| Failure case: invalid city | **skipped** | Requires `GROQ_API_KEY`, `DATABASE_URL`, and `OPENWEATHER_API_KEY` to reach `weather_agent` and `weather_server.py`. |
