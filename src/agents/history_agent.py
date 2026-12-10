"""Researches 2-4 notable landmarks' history strictly grounded in Tavily search results."""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from src.agents.prompts import (
    HISTORY_AGENT_PROMPT,
    HISTORY_SEARCH_QUERY,
    HISTORY_SYSTEM_PROMPT,
)
from src.clients.llm import get_llm
from src.config import settings
from src.graph.state import TravelState
from src.mcp_servers.remote import tavily_mcp_search
from src.utils.async_utils import bump_llm_calls, run_async, truncate

HISTORY_SEARCH_CHAR_LIMIT = 6000


def _is_usable_search_result(raw: object) -> bool:
    if raw is None:
        return False
    text = str(raw).strip()
    return bool(text) and text not in ("[]", "{}", "None", "null")


def history_agent(state: TravelState) -> dict:
    """Search Tavily for landmark history and synthesize grounded, paraphrased stories."""

    llm_calls = 0

    if not settings.TAVILY_API_KEY:
        return {
            "history_stories": "History & stories unavailable: TAVILY_API_KEY is missing.",
            "messages": [AIMessage(content="History & stories skipped (missing Tavily key)")],
            "llm_calls": 0,
        }

    query = HISTORY_SEARCH_QUERY.format(user_query=state["user_query"])

    try:
        search_results = run_async(tavily_mcp_search(query))

        if not _is_usable_search_result(search_results):
            return {
                "history_stories": (
                    "History & stories unavailable: search returned no usable results."
                ),
                "messages": [AIMessage(content="History & stories unavailable (empty search)")],
                "llm_calls": 0,
            }

        prompt = HISTORY_AGENT_PROMPT.format(
            user_query=state["user_query"],
            search_results=truncate(search_results, HISTORY_SEARCH_CHAR_LIMIT),
        )

        response = get_llm().invoke([
            SystemMessage(content=HISTORY_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        llm_calls = bump_llm_calls(state)
        stories_text = response.content

    except Exception as e:
        stories_text = f"History & stories unavailable: {str(e)}"

    return {
        "history_stories": stories_text,
        "messages": [AIMessage(content="History & stories fetched from search")],
        "llm_calls": llm_calls,
    }
