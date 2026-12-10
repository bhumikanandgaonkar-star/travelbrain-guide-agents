"""Shared state passed between every node of the travel graph."""

import operator
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage


class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    flight_results: str
    hotel_results: str
    itinerary: str
    llm_calls: Annotated[int, operator.add]
    weather_results: str
    hidden_gems: str
    history_stories: str
    local_guide: str
    estimated_cost: float
    budget_limit: float | None
    budget_feedback: str
    budget_retries: int
    within_budget: bool


def initial_state(user_query: str) -> TravelState:
    """Build the empty state the graph starts from."""

    from langchain_core.messages import HumanMessage

    return {
        "messages": [HumanMessage(content=user_query)],
        "user_query": user_query,
        "flight_results": "",
        "hotel_results": "",
        "weather_results": "",
        "hidden_gems": "",
        "history_stories": "",
        "local_guide": "",
        "itinerary": "",
        "llm_calls": 0,
        "estimated_cost": 0.0,
        "budget_limit": None,
        "budget_feedback": "",
        "budget_retries": 0,
        "within_budget": True,
    }
