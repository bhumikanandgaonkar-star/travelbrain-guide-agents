# 5. Originality Audit

This audit inspects every file and major code block in the repository to flag anything that looks adapted from official documentation, tutorials, or library examples. Nothing has been rewritten.

> **Note:** Without git blame or external URLs in comments, exact tutorial URLs are **unsure** unless standard official docs are obvious from the API usage. The project itself is licensed under **GPL-3.0** (`LICENSE`).

---

## Summary Table

| File & Lines | Pattern / Block | Likely Origin | License Allows Reuse? | Should You Credit It? |
|---|---|---|---|---|
| `src/mcp_servers/weather_server.py:1-84` | `FastMCP("Weather MCP Server")` + `@mcp.tool()` + OpenWeatherMap `requests.get` | Official MCP Python SDK `FastMCP` weather server quickstart & OpenWeatherMap API docs | Yes (MCP SDK is MIT; OpenWeather API is data service) | **Yes** — credit MCP Python SDK & OpenWeatherMap |
| `src/graph/state.py:9-17` | `TypedDict` with `Annotated[list[AnyMessage], operator.add]` | Official LangGraph `StateGraph` quickstart / `MessagesState` pattern | Yes (LangGraph is MIT) | **Yes** — credit LangGraph |
| `src/graph/graph.py:17-40` | `StateGraph`, `add_node`, `add_edge(START, ...)`, `.compile(checkpointer=...)` | Official LangGraph sequential workflow + persistence docs | Yes (LangGraph is MIT) | **Yes** — credit LangGraph |
| `src/clients/checkpointer.py:13-27` | `psycopg.connect(..., autocommit=True, row_factory=dict_row)` + `PostgresSaver` + `.setup()` | Official `langgraph-checkpoint-postgres` README / docs | Yes (MIT) | **Yes** — credit `langgraph-checkpoint-postgres` & `psycopg` |
| `src/mcp_servers/config.py:95-112` | `MultiServerMCPClient(MCP_SERVERS)` + `await client.get_tools(...)` | Official `langchain-mcp-adapters` README example | Yes (MIT) | **Yes** — credit `langchain-mcp-adapters` |
| `app.py:31-33` | `import nest_asyncio; nest_asyncio.apply()` | Standard Python/FastAPI workaround for nested `asyncio.run()` | Yes (`nest-asyncio` is BSD-2-Clause) | Optional (standard library usage) |
| `app.py:58-67, 103-109` | `StaticFiles` + `Jinja2Templates` + `TemplateResponse` | Official FastAPI Templates / Static Files tutorial | Yes (FastAPI is MIT) | **Yes** — credit FastAPI |
| `Dockerfile:6-25` | `COPY --from=ghcr.io/astral-sh/uv:0.9.17` + `uv sync --frozen --no-install-project --no-dev` | Official Astral `uv` Docker integration guide | Yes (`uv` is Apache-2.0 / MIT) | **Yes** — credit `uv` (Astral) |
| `src/clients/cache.py:1-269` | Redis JSON cache with `@cached` / `@async_cached`, reconnect backoff, `scan_iter` | Custom project code (uses standard `redis-py` client) | Original to this repo (GPL-3.0) | Credit `redis-py` as dependency |
| `src/config/session.py:1-143` & `src/api/sessions.py:1-121` | `ContextVar`-based per-session credential store + HTTP-only cookie | Custom project code | Original to this repo (GPL-3.0) | No external code credit needed |
| `frontend/static/js/markdown.js:1-254` | Zero-dependency HTML-escaping Markdown parser (`window.MD`) | Custom project code (or adapted from a minimal regex markdown tutorial — exact origin **unsure**) | Likely original / permissive | No third-party library used |
| `frontend/static/js/app.js:1-802` & `frontend/templates/index.html:1-221` | Chat UI, trip builder, progress bar, tabbed results | Custom project code | Original to this repo (GPL-3.0) | No external code credit needed |

---

## Detailed Notes

1. **`src/mcp_servers/weather_server.py:1-84`:**
   The structure (`FastMCP`, `@mcp.tool()`, `units="metric"`, `mcp.run()`) is almost identical to standard MCP weather-server examples, adapted to return two simplified dictionaries (`get_current_weather` and `get_forecast` limited to `data["list"][:5]`). Because `mcp` is MIT-licensed, reusing this pattern in a GPL-3.0 project is permitted.
2. **Third-party MCP servers (`src/mcp_servers/config.py:48-76`):**
   - `aviationstack-mcp` is **not** copied into your repo; it is installed/run as an external CLI tool via `uvx --with mcp<2 aviationstack-mcp` (`src/mcp_servers/config.py:72`, `Dockerfile:68`).
   - `tavily` is called remotely over HTTPS at `https://mcp.tavily.com/mcp/` (`src/mcp_servers/config.py:51-54`).
3. **GPL-3.0 Compatibility:**
   Your project's `LICENSE` is GPL-3.0. All Python dependencies in `pyproject.toml` that we checked (FastAPI, LangChain, LangGraph, MCP SDK, Redis, Requests, PyCountry, etc.) use permissive licenses (MIT / BSD / Apache-2.0) or GPL-compatible licenses (`psycopg` is LGPL-3.0), which are compatible with GPL-3.0. *(Exact license of `aviationstack-mcp` and `airportsdata` was not verified locally — marked `unsure` in `06_credits_draft.md`.)*
