"""Finds 3-5 lesser-known local hidden gems strictly grounded in Tavily search results."""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from src.agents.prompts import (
    HIDDEN_GEMS_AGENT_PROMPT,
    HIDDEN_GEMS_SEARCH_QUERY,
    HIDDEN_GEMS_SYSTEM_PROMPT,
)
from src.clients.llm import get_llm
from src.config import settings
from src.graph.state import TravelState
from src.mcp_servers.remote import tavily_mcp_search
from src.utils.async_utils import bump_llm_calls, run_async, truncate

HIDDEN_GEMS_SEARCH_CHAR_LIMIT = 5000


def _is_usable_search_result(raw: object) -> bool:
    if raw is None:
        return False
    text = str(raw).strip()
    return bool(text) and text not in ("[]", "{}", "None", "null")


def hidden_gems_agent(state: TravelState) -> dict:
    """Search Tavily for offbeat spots and ask the LLM to pick 3-5 grounded gems."""

    llm_calls = 0

    if not settings.TAVILY_API_KEY:
        return {
            "hidden_gems": "Hidden gems unavailable: TAVILY_API_KEY is missing.",
            "messages": [AIMessage(content="Hidden gems skipped (missing Tavily key)")],
            "llm_calls": 0,
        }

    query = HIDDEN_GEMS_SEARCH_QUERY.format(user_query=state["user_query"])

    try:
        search_results = run_async(tavily_mcp_search(query))

        if not _is_usable_search_result(search_results):
            return {
                "hidden_gems": "Hidden gems unavailable: search returned no usable results.",
                "messages": [AIMessage(content="Hidden gems unavailable (empty search)")],
                "llm_calls": 0,
            }

        prompt = HIDDEN_GEMS_AGENT_PROMPT.format(
            user_query=state["user_query"],
            search_results=truncate(search_results, HIDDEN_GEMS_SEARCH_CHAR_LIMIT),
        )

        response = get_llm().invoke([
            SystemMessage(content=HIDDEN_GEMS_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        llm_calls = bump_llm_calls(state)
        gems_text = response.content

    except Exception as e:
        gems_text = f"Hidden gems unavailable: {str(e)}"

    return {
        "hidden_gems": gems_text,
        "messages": [AIMessage(content="Hidden gems fetched from search")],
        "llm_calls": llm_calls,
    }
