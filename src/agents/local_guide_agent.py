"""Researches culture, best season, festivals, and packing advice grounded in Tavily search."""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from src.agents.prompts import (
    LOCAL_GUIDE_AGENT_PROMPT,
    LOCAL_GUIDE_CULTURE_QUERY,
    LOCAL_GUIDE_FESTIVALS_QUERY,
    LOCAL_GUIDE_SYSTEM_PROMPT,
)
from src.clients.llm import get_llm
from src.config import settings
from src.graph.state import TravelState
from src.mcp_servers.remote import tavily_mcp_search
from src.utils.async_utils import bump_llm_calls, run_async, truncate

LOCAL_GUIDE_SEARCH_CHAR_LIMIT = 6000


def _is_usable_search_result(raw: object) -> bool:
    if raw is None:
        return False
    text = str(raw).strip()
    return bool(text) and text not in ("[]", "{}", "None", "null")


def build_basic_packing_list(weather_results: str, user_query: str = "") -> str:
    """Build a deterministic weather-aware packing list when search is unavailable."""

    combined = f"{weather_results} {user_query}".lower()

    clothing = ["Comfortable walking shoes", "Breathable everyday layers"]
    if any(w in combined for w in ("rain", "shower", "monsoon", "drizzle", "wet")):
        clothing.append("Light rain jacket or compact umbrella")
    if any(w in combined for w in ("cold", "snow", "winter", "chilly", "freezing")) or any(
        t in combined for t in ("5c", "10c", "0c", "5°", "10°")
    ):
        clothing.append("Warm jacket, thermal layer, and closed-toe shoes")
    else:
        clothing.append("Sun hat and sunglasses for daytime outings")

    return "\n".join([
        "### d. What to Carry (general advice, not from search)",
        "- **Clothing:** " + "; ".join(clothing),
        "- **Documents:** Government ID / passport, travel bookings, and emergency contacts",
        "- **Health and Safety:** Basic first-aid kit, personal medications, sunscreen, and reusable water bottle",
        "- **Electronics:** Phone, power bank, charging cables, and universal travel adapter",
        "- **Local Specifics:** Small cash for local transit/markets and modest attire for religious sites",
    ])


def local_guide_agent(state: TravelState) -> dict:
    """Run at most 2 Tavily searches and synthesize a 4-part grounded local guide."""

    llm_calls = 0
    user_query = state["user_query"]
    weather_results = state.get("weather_results", "")
    fallback_packing = build_basic_packing_list(weather_results, user_query)

    if not settings.TAVILY_API_KEY:
        return {
            "local_guide": (
                "Local guide unavailable: TAVILY_API_KEY is missing.\n\n"
                + fallback_packing
            ),
            "messages": [AIMessage(content="Local guide skipped (missing Tavily key)")],
            "llm_calls": 0,
        }

    try:
        # At most 2 searches per trip to protect free-tier limits.
        culture_raw = run_async(
            tavily_mcp_search(LOCAL_GUIDE_CULTURE_QUERY.format(user_query=user_query))
        )
        festivals_raw = run_async(
            tavily_mcp_search(LOCAL_GUIDE_FESTIVALS_QUERY.format(user_query=user_query))
        )

        usable_culture = _is_usable_search_result(culture_raw)
        usable_festivals = _is_usable_search_result(festivals_raw)

        if not usable_culture and not usable_festivals:
            return {
                "local_guide": (
                    "Local guide unavailable: search returned no usable results.\n\n"
                    + fallback_packing
                ),
                "messages": [AIMessage(content="Local guide unavailable (empty search)")],
                "llm_calls": 0,
            }

        combined_search = (
            f"Culture & Season Results:\n{culture_raw if usable_culture else 'None'}\n\n"
            f"Festivals & Events Results:\n{festivals_raw if usable_festivals else 'None'}"
        )

        prompt = LOCAL_GUIDE_AGENT_PROMPT.format(
            user_query=user_query,
            weather_results=weather_results or "Not yet available",
            search_results=truncate(combined_search, LOCAL_GUIDE_SEARCH_CHAR_LIMIT),
        )

        response = get_llm().invoke([
            SystemMessage(content=LOCAL_GUIDE_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        llm_calls = bump_llm_calls(state)
        guide_text = response.content

    except Exception as e:
        guide_text = (
            f"Local guide unavailable: {str(e)}\n\n{fallback_packing}"
        )

    return {
        "local_guide": guide_text,
        "messages": [AIMessage(content="Local guide fetched from search")],
        "llm_calls": llm_calls,
    }
