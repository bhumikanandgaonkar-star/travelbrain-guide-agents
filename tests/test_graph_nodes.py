"""Tests for every LangGraph node and full graph execution with mocked LLM & MCP."""

from unittest.mock import patch

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver

from src.agents.budget_agent import budget_agent, extract_budget_limit, route_after_budget
from src.agents.final_agent import final_agent
from src.agents.flight_agent import flight_agent
from src.agents.hotel_agent import hotel_agent
from src.agents.itinerary_agent import itinerary_agent
from src.agents.weather_agent import weather_agent
from src.graph.graph import build_graph
from src.graph.state import initial_state


class StubLLM:
    def __init__(self, reply="Stub LLM output"):
        self.reply = reply
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return AIMessage(content=self.reply)


def test_flight_agent_success_and_error(sample_state):
    async def fake_aviation(tool_name, tool_args=None):
        return f"mock-{tool_name}"

    with patch("src.agents.flight_agent.aviation_mcp_call", side_effect=fake_aviation), \
         patch("src.agents.flight_agent.get_llm", return_value=StubLLM("Take IndiGo BOM->GOI")):
        res = flight_agent(sample_state)
    assert res["flight_results"] == "Take IndiGo BOM->GOI"
    assert res["llm_calls"] == 1

    with patch("src.agents.flight_agent.aviation_mcp_call", side_effect=RuntimeError("mcp down")):
        err = flight_agent(sample_state)
    assert "Flight information unavailable" in err["flight_results"]
    assert err["llm_calls"] == 0


def test_hotel_agent_success_and_error(sample_state):
    async def fake_tavily(query):
        return f"Hotels for: {query}"

    with patch("src.agents.hotel_agent.tavily_mcp_search", side_effect=fake_tavily):
        res = hotel_agent(sample_state)
    assert "Hotels for:" in res["hotel_results"]
    assert res["llm_calls"] == 0

    with patch("src.agents.hotel_agent.tavily_mcp_search", side_effect=RuntimeError("timeout")):
        err = hotel_agent(sample_state)
    assert "Hotel information unavailable" in err["hotel_results"]
    assert err["llm_calls"] == 0


def test_weather_agent_success_and_error(sample_state):
    async def fake_weather(city):
        return {"city": city, "temp": 30}

    async def fake_forecast(city):
        return {"city": city, "forecast": []}

    with patch("src.agents.weather_agent.extract_destination", return_value="Goa"), \
         patch("src.agents.weather_agent.weather_mcp_search", side_effect=fake_weather), \
         patch("src.agents.weather_agent.forecast_mcp_search", side_effect=fake_forecast):
        res = weather_agent(sample_state)
    assert "Goa" in res["weather_results"]
    assert res["llm_calls"] == 1

    with patch("src.agents.weather_agent.extract_destination", side_effect=RuntimeError("no key")):
        err = weather_agent(sample_state)
    assert "Weather information unavailable" in err["weather_results"]
    assert err["llm_calls"] == 0


def test_itinerary_agent_uses_budget_feedback(sample_state):
    sample_state["budget_feedback"] = "REDUCE COST: stay under 30000"
    llm = StubLLM("Day 1: Budget beach walk")
    with patch("src.agents.itinerary_agent.get_llm", return_value=llm):
        res = itinerary_agent(sample_state)
    assert res["itinerary"] == "Day 1: Budget beach walk"
    assert res["llm_calls"] == 1
    assert "REDUCE COST" in llm.prompts[0][1].content


def test_budget_agent_retry_cap_and_routing(sample_state):
    assert extract_budget_limit("Goa trip budget 30,000 INR") == 30000.0
    assert extract_budget_limit("Goa trip in July") is None

    sample_state["itinerary"] = "Luxury trip"
    with patch("src.agents.budget_agent.get_llm", return_value=StubLLM("45000")):
        r1 = budget_agent(sample_state)
    assert r1["within_budget"] is False
    assert r1["budget_retries"] == 1
    assert route_after_budget({**sample_state, **r1}) == "itinerary_agent"

    sample_state["budget_retries"] = 2
    with patch("src.agents.budget_agent.get_llm", return_value=StubLLM("45000")):
        r3 = budget_agent(sample_state)
    assert r3["within_budget"] is False
    assert r3["budget_retries"] == 2
    assert r3["budget_feedback"] == ""
    assert route_after_budget({**sample_state, **r3}) == "final_agent"


def test_final_agent(sample_state):
    with patch("src.agents.final_agent.get_llm", return_value=StubLLM("Final 7-section plan")):
        res = final_agent(sample_state)
    assert res["messages"][0].content == "Final 7-section plan"
    assert res["llm_calls"] == 1


def test_full_parallel_graph_with_mocked_dependencies():
    async def fake_aviation(tool_name, tool_args=None):
        return "BOM, GOI"

    async def fake_tavily(query):
        return "Budget Inn Goa"

    async def fake_weather(city):
        return {"city": city, "temp": 29}

    async def fake_forecast(city):
        return {"city": city, "forecast": []}

    class GraphLLM:
        def invoke(self, prompt):
            if isinstance(prompt, str):
                if "Extract only the destination" in prompt:
                    return AIMessage(content="Goa")
                if "Estimate the total trip cost" in prompt:
                    return AIMessage(content="22000")
            return AIMessage(content="Mocked plan output")

    llm = GraphLLM()
    with patch("src.agents.flight_agent.aviation_mcp_call", side_effect=fake_aviation), \
         patch("src.agents.hotel_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.weather_agent.weather_mcp_search", side_effect=fake_weather), \
         patch("src.agents.weather_agent.forecast_mcp_search", side_effect=fake_forecast), \
         patch("src.agents.destination.get_llm", return_value=llm), \
         patch("src.agents.flight_agent.get_llm", return_value=llm), \
         patch("src.agents.itinerary_agent.get_llm", return_value=llm), \
         patch("src.agents.budget_agent.get_llm", return_value=llm), \
         patch("src.agents.final_agent.get_llm", return_value=llm):
        compiled = build_graph().compile(checkpointer=MemorySaver())
        out = compiled.invoke(
            initial_state("Mumbai to Goa, 3 days, budget 30000 INR"),
            config={"configurable": {"thread_id": "test_full_1"}},
        )

    assert out["within_budget"] is True
    assert out["estimated_cost"] == 22000.0
    assert out["budget_retries"] == 0
    assert out["llm_calls"] == 5
    assert out["messages"][-1].content == "Mocked plan output"
