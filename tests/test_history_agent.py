"""Tests for history_agent grounding, conflicting sources, missing key, and labels."""

import re
from unittest.mock import MagicMock, patch

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver

from src.agents import hidden_gems_agent as hga
from src.agents import history_agent as ha
from src.graph.graph import build_graph
from src.graph.state import initial_state

GROUNDED_HISTORY_REPLY = """1. **Amber Fort (Amer Fort)**
- Claim Type: documented
- Era / Date Range: Late 16th century to early 18th century (begun ~1592 CE)
- Story: Built in red sandstone and marble above Maota Lake, Amber Fort served as the seat of the Kachwaha Rajput rulers before Jaipur was founded. Its halls blend Rajput and Mughal architectural styles, reflecting centuries of political alliances. Visitors walk through courtyards such as the Diwan-i-Aam and the mirrored Sheesh Mahal.
- Did You Know: The fort's Sheesh Mahal was designed so a single candle could illuminate the entire ceiling.
- Source URL(s): https://en.wikipedia.org/wiki/Amber_Fort

2. **Nahargarh Fort & Nahar Singh Bhomia Shrine**
- Claim Type: legend / local tradition
- Era / Date Range: 1734 CE (fort construction)
- Story: Built by Maharaja Sawai Jai Singh II as a defensive retreat overlooking Jaipur, Nahargarh Fort originally bore the name Sudarshangarh. According to local tradition, construction repeatedly stalled until a shrine was dedicated to the spirit of Rathore prince Nahar Singh Bhomia. The fort later saw peace negotiations during the 1857 uprising.
- Did You Know: A 19th-century stepwell inside the fort once supplied rainwater to the hilltop garrison.
- Source URL(s): https://www.tourism.rajasthan.gov.in/nahargarh-fort"""

CONFLICTING_SOURCES_REPLY = """1. **Hawa Mahal**
- Claim Type: documented
- Era / Date Range: 1799 CE
- Story: Commissioned by Maharaja Sawai Pratap Singh in 1799, Hawa Mahal's five-story honeycomb facade allowed royal women to observe street festivals unseen. Sources conflict on the exact count of small windows (jharokhas), with some tourism guides citing 953 and others citing 952. Its latticework channels cool breezes through the interior during hot summers.
- Did You Know: Despite its five-story exterior, the building has no ground-level foundation and leans slightly.
- Source URL(s): https://en.wikipedia.org/wiki/Hawa_Mahal, https://www.tourism.rajasthan.gov.in/hawa-mahal"""


def _check_each_story_has_url_and_label(text: str):
    blocks = re.split(r"\n(?=\d+\.\s)", text.strip())
    assert len(blocks) >= 1
    for block in blocks:
        assert "https://" in block or "http://" in block
        assert ("documented" in block) or ("legend / local tradition" in block)


def test_history_agent_normal_case_and_labels(sample_state):
    async def fake_tavily(query):
        return (
            "Amber Fort https://en.wikipedia.org/wiki/Amber_Fort | "
            "Nahargarh Fort https://www.tourism.rajasthan.gov.in/nahargarh-fort"
        )

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = AIMessage(content=GROUNDED_HISTORY_REPLY)

    with patch.object(ha.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.history_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.history_agent.get_llm", return_value=mock_llm):
        res = ha.history_agent(sample_state)

    assert res["llm_calls"] == 1
    _check_each_story_has_url_and_label(res["history_stories"])
    mock_llm.invoke.assert_called_once()


def test_history_agent_conflicting_sources(sample_state):
    async def fake_tavily(query):
        return (
            "Source A (953 windows): https://en.wikipedia.org/wiki/Hawa_Mahal | "
            "Source B (952 windows): https://www.tourism.rajasthan.gov.in/hawa-mahal"
        )

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = AIMessage(content=CONFLICTING_SOURCES_REPLY)

    with patch.object(ha.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.history_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.history_agent.get_llm", return_value=mock_llm):
        res = ha.history_agent(sample_state)

    assert "conflict" in res["history_stories"].lower()
    _check_each_story_has_url_and_label(res["history_stories"])
    sent_prompt = mock_llm.invoke.call_args[0][0][1].content
    assert "953 windows" in sent_prompt and "952 windows" in sent_prompt


def test_history_agent_empty_search_never_guesses(sample_state):
    async def fake_empty(query):
        return "[]"

    mock_llm = MagicMock()

    with patch.object(ha.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.history_agent.tavily_mcp_search", side_effect=fake_empty), \
         patch("src.agents.history_agent.get_llm", return_value=mock_llm):
        res = ha.history_agent(sample_state)

    assert "History & stories unavailable" in res["history_stories"]
    assert res["llm_calls"] == 0
    mock_llm.invoke.assert_not_called()


def test_history_agent_missing_tavily_key_skips_search_and_llm(sample_state):
    mock_search = MagicMock()
    mock_llm = MagicMock()

    with patch.object(ha.settings, "TAVILY_API_KEY", None), \
         patch("src.agents.history_agent.tavily_mcp_search", mock_search), \
         patch("src.agents.history_agent.get_llm", return_value=mock_llm):
        res = ha.history_agent(sample_state)

    assert "History & stories unavailable" in res["history_stories"]
    assert "TAVILY_API_KEY" in res["history_stories"]
    assert res["llm_calls"] == 0
    mock_search.assert_not_called()
    mock_llm.invoke.assert_not_called()


def test_history_agent_search_error_degrades_gracefully(sample_state):
    with patch.object(ha.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.history_agent.tavily_mcp_search", side_effect=RuntimeError("network error")):
        res = ha.history_agent(sample_state)

    assert "History & stories unavailable: network error" in res["history_stories"]
    assert res["llm_calls"] == 0


def test_full_graph_wires_history_and_hidden_gems_in_parallel():
    async def fake_aviation(tool_name, tool_args=None):
        return "BOM, JAI"

    async def fake_tavily(query):
        return "Amber Fort https://en.wikipedia.org/wiki/Amber_Fort"

    async def fake_weather(city):
        return {"city": city, "temp": 26}

    async def fake_forecast(city):
        return {"city": city, "forecast": []}

    class GraphLLM:
        def invoke(self, prompt):
            if isinstance(prompt, str):
                if "Extract only the destination" in prompt:
                    return AIMessage(content="Jaipur")
                if "Estimate the total trip cost" in prompt:
                    return AIMessage(content="22000")
            text = prompt[1].content if isinstance(prompt, list) else str(prompt)
            if "Select 3 to 5 lesser-known" in text:
                return AIMessage(content="1. **Panna Meena (from search)** - https://example.com")
            if "Identify 2 to 4 notable places" in text:
                return AIMessage(content=GROUNDED_HISTORY_REPLY)
            return AIMessage(content="Mocked plan with history")

    llm = GraphLLM()
    with patch.object(hga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch.object(ha.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.flight_agent.aviation_mcp_call", side_effect=fake_aviation), \
         patch("src.agents.hotel_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.hidden_gems_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.history_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.weather_agent.weather_mcp_search", side_effect=fake_weather), \
         patch("src.agents.weather_agent.forecast_mcp_search", side_effect=fake_forecast), \
         patch("src.agents.destination.get_llm", return_value=llm), \
         patch("src.agents.flight_agent.get_llm", return_value=llm), \
         patch("src.agents.hidden_gems_agent.get_llm", return_value=llm), \
         patch("src.agents.history_agent.get_llm", return_value=llm), \
         patch("src.agents.itinerary_agent.get_llm", return_value=llm), \
         patch("src.agents.budget_agent.get_llm", return_value=llm), \
         patch("src.agents.final_agent.get_llm", return_value=llm):
        compiled = build_graph().compile(checkpointer=MemorySaver())
        out = compiled.invoke(
            initial_state("Mumbai to Jaipur, 3 days, budget 30000 INR"),
            config={"configurable": {"thread_id": "test_history_graph"}},
        )

    assert "Amber Fort" in out["history_stories"]
    assert out["llm_calls"] == 7
    assert out["messages"][-1].content == "Mocked plan with history"
