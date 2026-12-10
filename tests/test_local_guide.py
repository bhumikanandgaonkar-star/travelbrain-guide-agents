"""Tests for local_guide_agent grounding, 2-search cap, weather packing fallback, and labels."""

from unittest.mock import MagicMock, patch

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver

from src.agents import hidden_gems_agent as hga
from src.agents import history_agent as ha
from src.agents import local_guide_agent as lga
from src.graph.graph import build_graph
from src.graph.state import initial_state

FULL_LOCAL_GUIDE_REPLY = """### a. Culture and Etiquette
- Dress modestly at temples by covering shoulders and knees (from search) — Source URL: https://www.tourism.rajasthan.gov.in/etiquette
- Greet elders respectfully with Namaste (from search) — Source URL: https://www.tourism.rajasthan.gov.in/etiquette
- Ask permission before photographing people or shrine interiors (from search) — Source URL: https://en.wikipedia.org/wiki/Jaipur

### b. Best Time to Visit
- Peak season is November to February with cool dry weather; April to June is hot off-season, and July to September is monsoon shoulder season (from search) — Source URL: https://www.tourism.rajasthan.gov.in/climate
- Travel date fit: good fit if visiting in winter, average in shoulder, poor in peak summer (general travel advice)

### c. Festivals and Events
- Teej Festival (Monsoon / July-August): Celebrates the monsoon with traditional processions; dates vary each year, verify before booking (from search) — Source URL: https://www.tourism.rajasthan.gov.in/festivals
- Gangaur (Spring / March-April): Multi-day cultural festival with folk music; dates vary each year, verify before booking (from search) — Source URL: https://www.tourism.rajasthan.gov.in/festivals

### d. What to Carry
- **Clothing:** Light cotton layers and modest temple attire (general travel advice)
- **Documents:** ID, hotel confirmations, and emergency contacts (general travel advice)
- **Health and Safety:** Sunscreen, oral rehydration salts, and personal medicines (general travel advice)
- **Electronics:** Phone, power bank, and Type-D/M travel adapter (general travel advice)
- **Local Specifics:** Small INR notes for auto-rickshaws and temple shoe-storage tips (from search) — Source URL: https://www.tourism.rajasthan.gov.in/etiquette"""


def test_local_guide_normal_all_four_parts_and_labels(sample_state):
    search_calls = []

    async def fake_tavily(query):
        search_calls.append(query)
        return "Official tourism etiquette https://www.tourism.rajasthan.gov.in/etiquette | Teej festival https://www.tourism.rajasthan.gov.in/festivals"

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = AIMessage(content=FULL_LOCAL_GUIDE_REPLY)

    with patch.object(lga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.local_guide_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.local_guide_agent.get_llm", return_value=mock_llm):
        res = lga.local_guide_agent(sample_state)

    text = res["local_guide"]
    assert res["llm_calls"] == 1
    assert len(search_calls) <= 2

    for heading in (
        "Culture and Etiquette",
        "Best Time to Visit",
        "Festivals and Events",
        "What to Carry",
    ):
        assert heading in text

    for group in ("Clothing:", "Documents:", "Health and Safety:", "Electronics:", "Local Specifics:"):
        assert group in text

    assert "dates vary" in text.lower()

    # Check every culture, season, and festival bullet has a URL or general advice label.
    for section_title in ("Culture and Etiquette", "Best Time to Visit", "Festivals and Events"):
        section_body = text.split(section_title)[1].split("###")[0]
        bullets = [ln for ln in section_body.splitlines() if ln.strip().startswith("-")]
        assert bullets
        for bullet in bullets:
            assert ("https://" in bullet) or ("general travel advice" in bullet.lower())


def test_local_guide_empty_search_returns_weather_packing_and_no_llm(sample_state):
    sample_state["weather_results"] = "Current Weather: light rain, 24C"

    async def fake_empty(query):
        return "[]"

    mock_llm = MagicMock()

    with patch.object(lga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.local_guide_agent.tavily_mcp_search", side_effect=fake_empty), \
         patch("src.agents.local_guide_agent.get_llm", return_value=mock_llm):
        res = lga.local_guide_agent(sample_state)

    text = res["local_guide"]
    assert "Local guide unavailable" in text
    assert "general advice, not from search" in text
    assert "rain jacket" in text.lower()
    assert res["llm_calls"] == 0
    mock_llm.invoke.assert_not_called()


def test_local_guide_missing_tavily_key_builds_weather_packing(sample_state):
    sample_state["weather_results"] = "Current Weather: cold snow, 5C"
    mock_search = MagicMock()
    mock_llm = MagicMock()

    with patch.object(lga.settings, "TAVILY_API_KEY", None), \
         patch("src.agents.local_guide_agent.tavily_mcp_search", mock_search), \
         patch("src.agents.local_guide_agent.get_llm", return_value=mock_llm):
        res = lga.local_guide_agent(sample_state)

    text = res["local_guide"]
    assert "Local guide unavailable" in text
    assert "TAVILY_API_KEY" in text
    assert "general advice, not from search" in text
    assert "Warm jacket" in text
    for group in ("Clothing:", "Documents:", "Health and Safety:", "Electronics:", "Local Specifics:"):
        assert group in text
    assert res["llm_calls"] == 0
    mock_search.assert_not_called()
    mock_llm.invoke.assert_not_called()


def test_local_guide_conflicting_sources_passed_to_llm(sample_state):
    async def fake_tavily(query):
        if "festivals" in query:
            return "Source 1: Festival in March https://example.com/1 | Source 2: Festival in April https://example.com/2"
        return "Source A: Tipping 10% https://example.com/a | Source B: No tipping expected https://example.com/b"

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = AIMessage(
        content=FULL_LOCAL_GUIDE_REPLY + "\nNote: Sources conflict on tipping customs."
    )

    with patch.object(lga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.local_guide_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.local_guide_agent.get_llm", return_value=mock_llm):
        res = lga.local_guide_agent(sample_state)

    sent_prompt = mock_llm.invoke.call_args[0][0][1].content
    assert "Tipping 10%" in sent_prompt and "No tipping expected" in sent_prompt
    assert "conflict" in res["local_guide"].lower()


def test_local_guide_search_error_degrades_gracefully(sample_state):
    with patch.object(lga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.local_guide_agent.tavily_mcp_search", side_effect=RuntimeError("rate limit")):
        res = lga.local_guide_agent(sample_state)

    assert "Local guide unavailable: rate limit" in res["local_guide"]
    assert "general advice, not from search" in res["local_guide"]
    assert res["llm_calls"] == 0


def test_full_graph_wires_all_six_parallel_agents():
    async def fake_aviation(tool_name, tool_args=None):
        return "BOM, JAI"

    async def fake_tavily(query):
        return "Official guide https://www.tourism.rajasthan.gov.in"

    async def fake_weather(city):
        return {"city": city, "temp": 25}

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
            if "Create a 4-part Local Guide" in text:
                return AIMessage(content=FULL_LOCAL_GUIDE_REPLY)
            return AIMessage(content="Mocked plan with local guide")

    llm = GraphLLM()
    with patch.object(hga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch.object(ha.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch.object(lga.settings, "TAVILY_API_KEY", "tvly-test-key"), \
         patch("src.agents.flight_agent.aviation_mcp_call", side_effect=fake_aviation), \
         patch("src.agents.hotel_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.hidden_gems_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.history_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.local_guide_agent.tavily_mcp_search", side_effect=fake_tavily), \
         patch("src.agents.weather_agent.weather_mcp_search", side_effect=fake_weather), \
         patch("src.agents.weather_agent.forecast_mcp_search", side_effect=fake_forecast), \
         patch("src.agents.destination.get_llm", return_value=llm), \
         patch("src.agents.flight_agent.get_llm", return_value=llm), \
         patch("src.agents.hidden_gems_agent.get_llm", return_value=llm), \
         patch("src.agents.history_agent.get_llm", return_value=llm), \
         patch("src.agents.local_guide_agent.get_llm", return_value=llm), \
         patch("src.agents.itinerary_agent.get_llm", return_value=llm), \
         patch("src.agents.budget_agent.get_llm", return_value=llm), \
         patch("src.agents.final_agent.get_llm", return_value=llm):
        compiled = build_graph().compile(checkpointer=MemorySaver())
        out = compiled.invoke(
            initial_state("Mumbai to Jaipur, 3 days, budget 30000 INR"),
            config={"configurable": {"thread_id": "test_local_guide_graph"}},
        )

    assert "Culture and Etiquette" in out["local_guide"]
    assert out["llm_calls"] == 8
    assert out["messages"][-1].content == "Mocked plan with local guide"
