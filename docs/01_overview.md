# 1. Project Overview

**TravelBrain** is a FastAPI + LangGraph multi-agent AI travel planner. A user types a plain-English trip request in the browser, and five sequential LangGraph agents gather live travel data via MCP (Model Context Protocol) tools and synthesize a structured trip plan using a Groq-hosted LLM, persisting conversation state in PostgreSQL and caching external calls in Redis.

> **Note on duplicate directory:** The workspace contains a nested `TravelBrain-Multi-Agent-AI-Travel-Planner-main/` subfolder (likely from extracting a zip archive inside itself). All active code lives in the root project directory listed below.

---

## Folder Tree (One Line Per File)

```text
TravelBrain-Multi-Agent-AI-Travel-Planner-main/
├── .dockerignore                  # Excludes .env, .git, caches, and local artifacts from Docker builds
├── .env.example                   # Template of required and optional environment variables (API keys, DB, Redis)
├── .gitignore                     # Git ignore rules for secrets, virtualenvs, and Python caches
├── .python-version                # Pins Python version for uv/pyenv
├── .vercelignore                  # Excludes backend files when deploying the static frontend to Vercel
├── app.py                         # FastAPI web server, API routes (/api/travel, /api/config, /health), and uvicorn entrypoint
├── docker-compose.yml             # Multi-service Docker setup (app, redis, optional local-db postgres)
├── Dockerfile                     # Multi-stage Docker image building Python 3.11 + uv venv + aviationstack-mcp
├── LICENSE                        # GNU General Public License v3.0 (GPL-3.0)
├── pyproject.toml                 # Project metadata and Python dependencies (uv / PEP 621)
├── README.md                      # User-facing documentation, setup guide, and usage instructions
├── uv.lock                        # Exact locked dependency versions for reproducible installs
├── vercel.json                    # Vercel static build config and /api/* + /health proxy rewrites to Render
├── scripts/
│   └── build-frontend.sh          # Copies frontend/templates/index.html and frontend/static/ into dist/ for Vercel
├── frontend/
│   ├── templates/
│   │   └── index.html             # Single-page HTML shell (topbar, setup gate, chat view, trip builder, settings modal)
│   └── static/
│       ├── css/styles.css         # Dark/light theme styling, aurora background, chat & tab layout
│       └── js/
│           ├── app.js             # Frontend controller: config checks, /api/travel calls, progress bar, tabbed results
│           └── markdown.js        # Zero-dependency HTML-escaping Markdown-to-HTML renderer (window.MD)
└── src/
    ├── __init__.py                # Marks src as a Python package
    ├── agents/
    │   ├── __init__.py            # Package marker
    │   ├── destination.py         # Extracts destination city/country from user query via LLM (Redis-cached)
    │   ├── final_agent.py         # Synthesizes all agent outputs into the final 7-section travel plan
    │   ├── flight_agent.py        # Queries AviationStack MCP (airports/airlines) and generates flight guidance via LLM
    │   ├── hotel_agent.py         # Searches hotel options via Tavily remote MCP server
    │   ├── itinerary_agent.py     # Combines flight, hotel, and weather results into a day-by-day itinerary via LLM
    │   ├── prompts.py             # Central store of all system and user prompt templates
    │   └── weather_agent.py       # Extracts destination and fetches current weather + forecast via local Weather MCP
    ├── api/
    │   ├── __init__.py            # Package marker
    │   ├── sessions.py            # In-memory per-session credential store keyed by HTTP-only cookie
    │   └── validation.py          # Live liveness checks for Groq API keys and PostgreSQL URLs
    ├── clients/
    │   ├── __init__.py            # Exports cache, checkpointer, llm modules
    │   ├── cache.py               # Optional Redis JSON cache with graceful fallback and @cached/@async_cached decorators
    │   ├── checkpointer.py        # PostgreSQL-backed LangGraph PostgresSaver checkpointer (cached per DB URL)
    │   └── llm.py                 # ChatGroq LLM client factory (cached per model + API key)
    ├── config/
    │   ├── __init__.py            # Package marker
    │   ├── session.py             # ContextVar-based per-request credential resolution (session overrides .env)
    │   └── settings.py            # Loads .env, sets certifi CA bundle, defines all env vars, TTLs, and limits
    ├── graph/
    │   ├── __init__.py            # Package marker
    │   ├── graph.py               # Builds and compiles the 5-node sequential LangGraph StateGraph
    │   ├── runner.py              # Entry point run_travel_agent() called by FastAPI (also runnable as CLI)
    │   └── state.py               # TravelState TypedDict and initial_state() factory
    ├── mcp_servers/
    │   ├── __init__.py            # Package marker
    │   ├── config.py              # Registry of remote (Tavily HTTP) and local (AviationStack, Weather stdio) MCP servers
    │   ├── diagnostics.py         # CLI/async health check script for all MCP servers
    │   ├── local.py               # Async wrappers + Redis caching for AviationStack and Weather stdio MCP tools
    │   ├── remote.py              # Async wrapper + Redis caching for Tavily HTTP MCP search tool
    │   └── weather_server.py      # Custom FastMCP server wrapping OpenWeatherMap current & forecast APIs
    └── utils/
        ├── __init__.py            # Package marker
        └── async_utils.py         # run_async(), bump_llm_calls(), and truncate() helpers
```

---

## Entry Point & Run Order

### Web Server Entry Point (Primary)
- **File:** `app.py:275-283` (`uvicorn.run("app:app", ...)`)
- **Command:** `uv run python app.py` (or `uvicorn app:app --host 0.0.0.0 --port 8000` in `Dockerfile:85`).
- **Startup order:**
  1. `app.py` imports `src.config.settings` (via `src.config.session` and `src.clients.cache`), which runs `load_dotenv()` and sets `SSL_CERT_FILE` / `REQUESTS_CA_BUNDLE` (`src/config/settings.py:14-19`).
  2. `app.py:32-33` applies `nest_asyncio.apply()` so synchronous LangGraph nodes can call `asyncio.run(...)` inside FastAPI's event loop.
  3. FastAPI mounts `/static` (`app.py:58-62`) and Jinja2 templates (`app.py:65-67`).
  4. User opens `GET /` (`app.py:103-109`), which renders `frontend/templates/index.html` and loads `frontend/static/js/app.js` + `markdown.js`.
  5. Frontend checks `GET /api/config` (`app.py:116-123`) to verify `GROQ_API_KEY` and `DATABASE_URL` are present (either in `.env` or session).
  6. User submits a trip prompt -> `POST /api/travel` (`app.py:186-242`) -> `run_travel_agent()` (`src/graph/runner.py:10-39`).

### CLI / Diagnostic Entry Points (Secondary)
- **Graph CLI runner:** `python -m src.graph.runner` (`src/graph/runner.py:42-50`) runs a hardcoded Paris trip query directly without FastAPI.
- **MCP diagnostics:** `python -m src.mcp_servers.diagnostics` (`src/mcp_servers/diagnostics.py:61-76`) tests connectivity to `tavily`, `aviationstack`, and `weather` MCP servers.
- **Standalone Weather MCP server:** `src/mcp_servers/weather_server.py:83-84` (`mcp.run()`) is spawned automatically as a `stdio` child process by `MultiServerMCPClient` (`src/mcp_servers/config.py:78-88`).

---

## Full Pipeline: Raw Input to Final Output

1. **HTTP Request & Validation (`app.py:186-206`):**
   - `POST /api/travel` receives JSON `{ "message": "...", "thread_id": "..." }`.
   - Reads session cookie (`travelbrain_session`) via `get_credentials_for()` (`src/api/sessions.py:51-68`) and binds credentials to the request context via `with use_credentials(credentials):` (`src/config/session.py:50-58`).
   - Rejects empty messages with HTTP `400`.
2. **State Initialization (`src/graph/runner.py:10-27`, `src/graph/state.py:19-32`):**
   - `require("GROQ_API_KEY", "DATABASE_URL")` verifies credentials (raises `MissingCredentialsError` -> HTTP `428` if missing).
   - Generates `thread_id` (`user_<uuid>`) if none was passed.
   - `initial_state(user_input)` creates the starting `TravelState` dict with `messages=[HumanMessage(content=user_query)]` and empty strings for `flight_results`, `hotel_results`, `weather_results`, `itinerary`, and `llm_calls=0`.
3. **Graph Compilation & Checkpointing (`src/graph/graph.py:17-51`, `src/clients/checkpointer.py:22-35`):**
   - `get_travel_graph()` compiles the 5-node sequential `StateGraph` with a PostgreSQL `PostgresSaver` checkpointer keyed by `thread_id`.
4. **Stage 1 — `flight_agent` (`src/agents/flight_agent.py:16-50`):**
   - Calls local `aviationstack` MCP server (`list_airports`, `list_airlines`, cached 7 days in Redis).
   - Truncates payloads to `3000` chars (`AIRPORT_DATA_CHAR_LIMIT`, `AIRLINE_DATA_CHAR_LIMIT`) and asks Groq LLM to generate 7 flight-guidance points.
   - Updates `flight_results`, appends `AIMessage("Flight recommendations generated")`, increments `llm_calls`.
5. **Stage 2 — `hotel_agent` (`src/agents/hotel_agent.py:11-22`):**
   - Formats `"Best hotels for {user_query}"` and calls remote `tavily` HTTP MCP tool `tavily_search` (cached 6 hours in Redis).
   - Updates `hotel_results`, appends `AIMessage`, increments `llm_calls` (note: even though `hotel_agent` makes no LLM call, it still calls `bump_llm_calls(state)`).
6. **Stage 3 — `weather_agent` (`src/agents/weather_agent.py:12-26`):**
   - Calls `extract_destination(user_query)` (`src/agents/destination.py:9-20`, LLM call cached 24h in Redis) to isolate the city/country name.
   - Calls local `weather` MCP server (`get_current_weather` cached 10m, `get_forecast` cached 1h) against OpenWeatherMap.
   - Formats `weather_results` using `WEATHER_RESULTS_TEMPLATE`.
7. **Stage 4 — `itinerary_agent` (`src/agents/itinerary_agent.py:11-28`):**
   - Feeds `user_query`, `flight_results`, `hotel_results`, and `weather_results` into `ITINERARY_AGENT_PROMPT` and invokes Groq LLM.
   - Updates `itinerary`, appends the `AIMessage` response, increments `llm_calls`.
8. **Stage 5 — `final_agent` (`src/agents/final_agent.py:11-28`):**
   - Feeds all previous outputs (`user_query`, `flight_results`, `hotel_results`, `weather_results`, `itinerary`) into `FINAL_AGENT_PROMPT` and invokes Groq LLM to produce a 7-section Markdown travel plan.
   - Appends the final `AIMessage` to `messages` and increments `llm_calls`.
9. **Response & UI Rendering (`src/graph/runner.py:29-39`, `app.py:208-219`, `frontend/static/js/app.js`):**
   - `run_travel_agent` extracts `result["messages"][-1].content` as `answer` and returns all fields in JSON.
   - `app.js` renders the response in `index.html` using `window.MD.render()` (`frontend/static/js/markdown.js`) across tabbed views (**Plan**, **Itinerary**, **Flights**, **Hotels**, **Weather**).
