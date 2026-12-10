"""Tests for hidden_gems_agent grounding, missing key, empty search, and format."""

from unittest.mock import MagicMock, patch

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver

from src.agents import hidden_gems_agent as hga
from src.graph.graph import build_graph
from src.graph.state import initial_state

GROUNDED_GEMS_REPLY = """1. **Chorao Island Ferry & Bird Sanctuary (from search)**
- Special: Quiet mangrove backwaters and migratory birds away from beach crowds.
- Area/Locality: Ilhas / Chorao Island, North Goa.
- Best time to visit: Early morning (6:30 AM - 9:00 AM).
- Source URL: https://example.com/goa-offbeat

2. **Netravali Bubble Lake (from search)**
- Special: Natural spring where clapping causes bubbles to rise from the pond floor.
- Area/Locality: Netravali Wildlife Sanctuary, South Goa.
- Best time to visit: Morning to midday.
- Source URL: https://example.com/goa-offbeat

3. **Cabo de Rama Fort Cliffside (from search)**
- Special: Peaceful coastal ruins with dramatic Arabian Sea views and almost no crowds.
- Area/Locality: Canacona, South Goa.
- Best time to visit: Late afternoon before sunset.
- Source URL: https://example.com/goa-south-gems"""


def test_hidden_gems_normal_grounded_format(sample_state):
    async def fake_tavily(query):
        return (
            "Chorao Island Bird Sanctuary https://example.com/goa-offbeat | "
            "Netravali Bubble Lake https://example.com/goa-offbeat | "
            "Cabo de Rama Fort https://example.com/goa-south-gems"
        )

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = AIMessage(content=GROUNDED_GEMS_REPLY)

    with patch.object(hga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.hidden_gems_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.hidden_gems_agent.get_llm", return_value=mock_llm):
        res = hga.hidden_gems_agent(sample_state)

    text = res["hidden_gems"]
    assert res["llm_calls"] == 1
    assert text.count("(from search)") == 3
    assert "Source URL: https://example.com/" in text
    assert "Best time to visit:" in text
    assert "Area/Locality:" in text
    mock_llm.invoke.assert_called_once()


def test_hidden_gems_empty_search_never_invents_places(sample_state):
    async def fake_empty(query):
        return "[]"

    mock_llm = MagicMock()

    with patch.object(hga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.hidden_gems_agent.tavily_mcp_search", side_effect=fake_empty), \
         patch("src.agents.hidden_gems_agent.get_llm", return_value=mock_llm):
        res = hga.hidden_gems_agent(sample_state)

    assert "Hidden gems unavailable" in res["hidden_gems"]
    assert res["llm_calls"] == 0
    mock_llm.invoke.assert_not_called()


def test_hidden_gems_missing_tavily_key_skips_search_and_llm(sample_state):
    mock_search = MagicMock()
    mock_llm = MagicMock()

    with patch.object(hga.settings, "TAVILY_API_KEY", None), \
         patch("src.agents.hidden_gems_agent.tavily_mcp_search", mock_search), \
         patch("src.agents.hidden_gems_agent.get_llm", return_value=mock_llm):
        res = hga.hidden_gems_agent(sample_state)

    assert "Hidden gems unavailable" in res["hidden_gems"]
    assert "TAVILY_API_KEY" in res["hidden_gems"]
    assert res["llm_calls"] == 0
    mock_search.assert_not_called()
    mock_llm.invoke.assert_not_called()


def test_hidden_gems_search_error_degrades_gracefully(sample_state):
    with patch.object(hga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.hidden_gems_agent.tavily_mcp_search", side_effect=RuntimeError("tavily down")):
        res = hga.hidden_gems_agent(sample_state)

    assert "Hidden gems unavailable: tavily down" in res["hidden_gems"]
    assert res["llm_calls"] == 0


def test_full_graph_wires_hidden_gems_into_itinerary_and_final():
    async def fake_aviation(tool_name, tool_args=None):
        return "BOM, GOI"

    async def fake_tavily(query):
        return "Chorao Island https://example.com/goa-offbeat"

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
            text = prompt[1].content if isinstance(prompt, list) else str(prompt)
            if "Select 3 to 5 lesser-known" in text:
                return AIMessage(content=GROUNDED_GEMS_REPLY)
            return AIMessage(content="Mocked plan with hidden gems")

    llm = GraphLLM()
    with patch.object(hga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.flight_agent.aviation_mcp_call", side_effect=fake_aviation), \
         patch("src.agents.hotel_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.hidden_gems_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.weather_agent.weather_mcp_search", side_effect=fake_weather), \
         patch("src.agents.weather_agent.forecast_mcp_search", side_effect=fake_forecast), \
         patch("src.agents.destination.get_llm", return_value=llm), \
         patch("src.agents.flight_agent.get_llm", return_value=llm), \
         patch("src.agents.hidden_gems_agent.get_llm", return_value=llm), \
         patch("src.agents.itinerary_agent.get_llm", return_value=llm), \
         patch("src.agents.budget_agent.get_llm", return_value=llm), \
         patch("src.agents.final_agent.get_llm", return_value=llm):
        compiled = build_graph().compile(checkpointer=MemorySaver())
        out = compiled.invoke(
            initial_state("Mumbai to Goa, 3 days, budget 30000 INR"),
            config={"configurable": {"thread_id": "test_gems_graph"}},
        )

    assert "Chorao Island" in out["hidden_gems"]
    assert out["llm_calls"] == 6
    assert out["messages"][-1].content == "Mocked plan with hidden gems"
