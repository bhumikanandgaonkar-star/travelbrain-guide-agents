# 6. Credits Draft (For `README.md`)

Below is a ready-to-paste `## 🙏 Credits & Acknowledgements` section for `README.md`, listing every library, data/API service, MCP server, and tooling used in `pyproject.toml`, `Dockerfile`, and `src/`.

> **Note:** Licenses for packages not inspected directly in `uv.lock` / PyPI metadata are marked where standard; verify `airportsdata` and `aviationstack-mcp` licenses before publishing if strict compliance is required.

---

```markdown
## 🙏 Credits & Acknowledgements

TravelBrain is built on the following open-source libraries, MCP servers, and live data services:

### Core Frameworks & AI
- **[LangGraph](https://github.com/langchain-ai/langgraph)** & **[langgraph-checkpoint-postgres](https://github.com/langchain-ai/langgraph)** — Multi-agent state graph orchestration and PostgreSQL thread persistence (MIT License)
- **[LangChain](https://github.com/langchain-ai/langchain)** & **[langchain-groq](https://github.com/langchain-ai/langchain)** — LLM abstraction and Groq inference integration (MIT License)
- **[langchain-mcp-adapters](https://github.com/langchain-ai/langchain-mcp-adapters)** — Connects LangChain/LangGraph to local and remote MCP servers (MIT License)
- **[Model Context Protocol (MCP) Python SDK](https://github.com/modelcontextprotocol/python-sdk)** — `FastMCP` server framework used by `src/mcp_servers/weather_server.py` (MIT License)

### Web Backend & Infrastructure
- **[FastAPI](https://fastapi.tiangolo.com/)** — HTTP API and static/template serving (MIT License)
- **[Uvicorn](https://www.uvicorn.org/)** — ASGI web server (BSD-3-Clause License)
- **[Jinja2](https://jinja.palletsprojects.com/)** — HTML template rendering (BSD-3-Clause License)
- **[psycopg](https://www.psycopg.org/)** & **[psycopg-pool](https://www.psycopg.org/)** — PostgreSQL driver for LangGraph checkpointing (LGPL-3.0 License)
- **[redis-py](https://github.com/redis/redis-py)** — Optional Redis caching client (MIT License)
- **[nest-asyncio](https://github.com/erdewit/nest_asyncio)** — Allows nested `asyncio.run()` calls inside FastAPI (BSD-2-Clause License)
- **[python-dotenv](https://github.com/theskumar/python-dotenv)** — `.env` configuration loading (BSD-3-Clause License)
- **[Requests](https://requests.readthedocs.io/)** — HTTP client for OpenWeatherMap and credential checks (Apache-2.0 License)
- **[uv](https://docs.astral.sh/uv/)** — Python package and tool management in local dev and Docker builds (Apache-2.0 / MIT License)

### External APIs, Datasets & MCP Servers
- **[Groq](https://groq.com/)** — Hosted LLM inference (`GROQ_MODEL`, default `openai/gpt-oss-20b`)
- **[Tavily](https://tavily.com/)** — Remote MCP web search server (`https://mcp.tavily.com/mcp/`) for hotel discovery
- **[AviationStack](https://aviationstack.com/)** & **`aviationstack-mcp`** — Airport and airline reference data via local stdio MCP (`uvx aviationstack-mcp`; license: unsure — verify on PyPI)
- **[OpenWeatherMap](https://openweathermap.org/api)** — Current weather and 5-day/3-hour forecast API
- **[airportsdata](https://pypi.org/project/airportsdata/)** & **[pycountry](https://pypi.org/project/pycountry/)** — Listed in `pyproject.toml` dependencies (MIT / LGPL-2.1; `airportsdata` license: unsure — verify on PyPI)

### Code & Pattern Attribution
- Multi-agent graph structure (`src/graph/graph.py`, `src/graph/state.py`), PostgreSQL checkpointer setup (`src/clients/checkpointer.py`), `FastMCP` weather server (`src/mcp_servers/weather_server.py`), and multi-stage `uv` Dockerfile (`Dockerfile`) follow patterns from the official LangGraph, MCP Python SDK, FastAPI, and Astral `uv` documentation.
```
