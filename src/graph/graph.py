"""Wires the agents together into the LangGraph workflow."""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from src.agents.budget_agent import budget_agent, route_after_budget
from src.agents.final_agent import final_agent
from src.agents.flight_agent import flight_agent
from src.agents.hidden_gems_agent import hidden_gems_agent
from src.agents.history_agent import history_agent
from src.agents.hotel_agent import hotel_agent
from src.agents.itinerary_agent import itinerary_agent
from src.agents.local_guide_agent import local_guide_agent
from src.agents.weather_agent import weather_agent
from src.clients.checkpointer import get_checkpointer
from src.config.session import resolve_database_url
from src.graph.state import TravelState


def build_graph() -> StateGraph:
    """Build the uncompiled graph. Useful for tests and for visualisation."""

    graph = StateGraph(TravelState)

    graph.add_node("flight_agent", flight_agent)
    graph.add_node("hotel_agent", hotel_agent)
    graph.add_node("weather_agent", weather_agent)
    graph.add_node("hidden_gems_agent", hidden_gems_agent)
    graph.add_node("history_agent", history_agent)
    graph.add_node("local_guide_agent", local_guide_agent)
    graph.add_node("itinerary_agent", itinerary_agent)
    graph.add_node("budget_agent", budget_agent)
    graph.add_node("final_agent", final_agent)

    graph.add_edge(START, "flight_agent")
    graph.add_edge(START, "hotel_agent")
    graph.add_edge(START, "weather_agent")
    graph.add_edge(START, "hidden_gems_agent")
    graph.add_edge(START, "history_agent")
    graph.add_edge(START, "local_guide_agent")
    graph.add_edge(
        [
            "flight_agent",
            "hotel_agent",
            "weather_agent",
            "hidden_gems_agent",
            "history_agent",
            "local_guide_agent",
        ],
        "itinerary_agent",
    )
    graph.add_edge("itinerary_agent", "budget_agent")
    graph.add_conditional_edges(
        "budget_agent",
        route_after_budget,
        {
            "itinerary_agent": "itinerary_agent",
            "final_agent": "final_agent",
        },
    )
    graph.add_edge("final_agent", END)

    return graph


@lru_cache(maxsize=4)
def _compiled_graph(database_url: str | None):
    return build_graph().compile(checkpointer=get_checkpointer(database_url))


def get_travel_graph():
    """
    Compile the graph against whichever database the current session
    resolves to (or the bounded in-memory checkpointer when unset).
    """

    return _compiled_graph(resolve_database_url())
