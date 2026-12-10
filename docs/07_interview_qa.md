# 7. Interview Prep (15 Q&A)

All answers below are grounded in the actual code in this repository.

---

### 1. What does TravelBrain do, and what is the high-level architecture?
**Answer:** It is a multi-agent AI travel planner. A FastAPI backend (`app.py`) serves a single-page HTML/JS frontend (`frontend/`) and exposes `POST /api/travel` (`app.py:186`). That endpoint calls `run_travel_agent()` (`src/graph/runner.py:10`), which runs a 5-node sequential LangGraph `StateGraph` (`src/graph/graph.py:17-35`) backed by Groq LLMs, local/remote MCP tools, PostgreSQL checkpointing, and optional Redis caching.

### 2. Why did you use LangGraph instead of a single LLM prompt?
**Answer:** A single prompt cannot fetch live hotel listings, airport/airline lists, or current weather. LangGraph (`src/graph/graph.py:17-35`) breaks the task into specialized nodes (`flight_agent`, `hotel_agent`, `weather_agent`, `itinerary_agent`, `final_agent`) that share a typed state (`TravelState` in `src/graph/state.py:9-16`) and persist conversation history in PostgreSQL (`PostgresSaver` in `src/clients/checkpointer.py:23-27`).

### 3. Why are the agents wired sequentially instead of in parallel?
**Answer:** In `src/graph/graph.py:28-33`, edges go `START -> flight_agent -> hotel_agent -> weather_agent -> itinerary_agent -> final_agent -> END`. That keeps the graph simple and deterministic, though `flight_agent`, `hotel_agent`, and `weather_agent` only read `user_query` (not each other's outputs) and *could* be parallelized in the future to reduce the 30–90s latency (`README.md:127`).

### 4. How do the agents access external data? What is MCP?
**Answer:** They use the Model Context Protocol (MCP) via `MultiServerMCPClient` (`src/mcp_servers/config.py:95-99`). Remote tools (Tavily hotel search) use `streamable_http` (`src/mcp_servers/config.py:48-56`), while local tools (`aviationstack-mcp` via `uvx` and our custom `weather_server.py` via `sys.executable`) run as `stdio` child processes (`src/mcp_servers/config.py:63-89`).

### 5. Why do you pin `mcp<2` for `aviationstack-mcp`?
**Answer:** As documented in `src/mcp_servers/config.py:68-72` and `Dockerfile:63-66`, `aviationstack-mcp` imports `mcp.server.fastmcp`, which `mcp` 2.x renamed to `MCPServer`. Pinning `--with mcp<2` in `uvx` prevents it from crashing on import.

### 6. Why is `nest_asyncio.apply()` in `app.py`?
**Answer:** FastAPI runs inside an active `asyncio` event loop, but the LangGraph nodes (`flight_agent`, `hotel_agent`, `weather_agent`) are synchronous functions that call `asyncio.run(...)` via `run_async()` (`src/utils/async_utils.py:14-17`). Without `nest_asyncio.apply()` (`app.py:32-33`), `asyncio.run()` would raise `RuntimeError: asyncio.run() cannot be called from a running event loop`.

### 7. How do you prevent large API responses from breaking the LLM prompt?
**Answer:** `flight_agent` passes the AviationStack `airports` and `airlines` payloads through `truncate(..., limit=3000)` (`src/agents/flight_agent.py:30-31`, `src/config/settings.py:55-56`, `src/utils/async_utils.py:26-29`). Similarly, `weather_server.py:65` slices the forecast to the first 5 entries (`data["list"][:5]`).

### 8. Why is there no TF-IDF, embeddings, or model training in this project?
**Answer:** TravelBrain relies on zero-shot inference with a hosted LLM (`ChatGroq`, default `"openai/gpt-oss-20b"` in `src/config/settings.py:48`) and live API/web search (Tavily, AviationStack, OpenWeatherMap). There is no static local corpus to index or train on.

### 9. How does caching work, and what happens if Redis goes down?
**Answer:** `src/clients/cache.py` provides `@cached` and `@async_cached` decorators using SHA-256 hashes of `(args, kwargs)` (`build_key` at `cache.py:135-146`) and JSON serialization (not pickle, for security). If `REDIS_URL` is unset or Redis fails, `get_client()` returns `None` (`cache.py:38-83`), falls through to the live call, and retries connecting after `CACHE_RECONNECT_SECONDS = 60` (`settings.py:77`).

### 10. Why do different cached calls have different TTLs?
**Answer:** In `src/config/settings.py:81-87`, TTLs match how fast data changes: airports/airlines = 7 days (`604800s`), destination extraction = 24 hours (`86400s`), hotel search = 6 hours (`21600s`), weather forecast = 1 hour (`3600s`), and current weather = 10 minutes (`600s`). Live flight status is never cached (`src/mcp_servers/local.py:85-86`).

### 11. How are user-supplied API keys handled securely?
**Answer:** Users can enter `GROQ_API_KEY` and `DATABASE_URL` in the Settings modal (`POST /api/config` in `app.py:126-169`). Keys are validated live (`src/api/validation.py`), stored only in server process memory (`src/api/sessions.py:25-98`) keyed by an `HttpOnly` cookie (`travelbrain_session`), and bound per request using a `ContextVar` (`src/config/session.py:29-58`). They are never written to disk, Redis, or PostgreSQL, and never returned to the browser.

### 12. How do you evaluate the quality of the generated travel plans?
**Answer:** Currently, there is **no automated evaluation** (no test suite, BLEU/ROUGE, or LLM-as-a-judge scripts) in the repo. We only have runtime liveness checks (`/health`, `src/api/validation.py`, `src/mcp_servers/diagnostics.py`) and an `llm_calls` counter (`src/graph/state.py:15`).

### 13. What are the biggest limitations or bugs you know about in the current code?
**Answer:**
1. `flight_agent` only fetches `list_airports` and `list_airlines` (`src/agents/flight_agent.py:22-23`), so airfare ranges are LLM estimates, not live ticket prices.
2. `truncate(..., 3000)` slices raw text blindly rather than filtering by destination.
3. Only `flight_agent` has `try/except` (`flight_agent.py:41-42`); failures in other agents crash the request with HTTP `500`.
4. `hotel_agent.py:21` increments `llm_calls` without calling an LLM, while `weather_agent.py` does not increment it when `extract_destination` calls the LLM.
5. `run_travel_agent` passes `initial_state(user_input)` on every call (`src/graph/runner.py:24-27`), resetting `flight_results`, `hotel_results`, `weather_results`, and `itinerary` to `""` on follow-up turns.

### 14. How does the frontend prevent XSS from LLM-generated Markdown?
**Answer:** `frontend/static/js/markdown.js:10-23` calls `escapeHtml()` on all text *before* applying Markdown regex replacements, and `formatRun()` (`markdown.js:26-29`) only allows `http(s)://`, `mailto:`, `/`, or `#` links—blocking `javascript:` URLs.

### 15. How is the app deployed?
**Answer:** Two ways: (1) Full-stack container via `Dockerfile` + `docker-compose.yml` (FastAPI + Redis, plus an optional `local-db` Postgres profile), or (2) split deployment where `vercel.json` + `scripts/build-frontend.sh` serve the static `dist/` frontend on Vercel and rewrite `/api/*` and `/health` to the backend on Render (`vercel.json:6-15`).

---

## Top 5 Parts of the Code to Study First

1. **`src/graph/graph.py` & `src/graph/state.py`** — The core architecture: how the 5 agents are wired together and what data flows between them.
2. **`src/agents/flight_agent.py` & `src/agents/weather_agent.py`** — Best examples of how MCP tools, `run_async()`, `truncate()`, and `ChatGroq` actually work inside a node.
3. **`src/mcp_servers/config.py` & `src/mcp_servers/weather_server.py`** — Explains local (`stdio`) vs. remote (`streamable_http`) MCP servers and how your custom OpenWeather tool is built.
4. **`app.py` (especially lines 186–242)** — The FastAPI request lifecycle, session credential binding (`use_credentials`), and error handling (`400`, `428`, `500`).
5. **`src/clients/cache.py` & `src/config/session.py`** — The two cleanest systems-engineering pieces in the repo (graceful Redis fallback + `ContextVar` per-session key isolation).
