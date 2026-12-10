"""Checks estimated itinerary cost against the user's stated budget."""

import re

from langchain_core.messages import AIMessage

from src.agents.prompts import BUDGET_ESTIMATION_PROMPT
from src.clients.llm import get_llm
from src.graph.state import TravelState
from src.utils.async_utils import bump_llm_calls

MAX_BUDGET_RETRIES = 2

_BUDGET_PATTERNS = [
    re.compile(
        r"(?:budget|under|max(?:imum)?|within|limit)\s*(?:of|is|:)?\s*(?:INR|Rs\.?|USD|EUR|GBP|[\$₹€£])?\s*([\d,]+(?:\.\d+)?)",
        re.IGNORECASE,
    ),
    re.compile(
        r"([\d,]+(?:\.\d+)?)\s*(?:INR|USD|EUR|GBP|rupees|dollars)\s*(?:budget|max|limit)?",
        re.IGNORECASE,
    ),
]


def extract_budget_limit(user_query: str) -> float | None:
    """Extract a numeric budget from the user query, or return None if unstated."""

    for pattern in _BUDGET_PATTERNS:
        match = pattern.search(user_query)
        if match:
            raw = match.group(1).replace(",", "")
            try:
                value = float(raw)
                if value > 0:
                    return value
            except ValueError:
                continue
    return None


def _parse_first_number(text: str) -> float | None:
    match = re.search(r"[\d,]+(?:\.\d+)?", text or "")
    if not match:
        return None
    try:
        return float(match.group(0).replace(",", ""))
    except ValueError:
        return None


def estimate_itinerary_cost(itinerary: str, user_query: str) -> tuple[float, int]:
    """Estimate total cost via LLM, returning (estimated_cost, llm_calls_used)."""

    prompt = BUDGET_ESTIMATION_PROMPT.format(
        user_query=user_query,
        itinerary=itinerary,
    )

    try:
        response = get_llm().invoke(prompt)
        parsed = _parse_first_number(response.content)
        if parsed is not None:
            return parsed, 1
        return 0.0, 1
    except Exception:
        fallback = _parse_first_number(itinerary)
        return (fallback if fallback is not None else 0.0), 0


def budget_agent(state: TravelState) -> dict:
    """Compare estimated itinerary cost to the user's budget and request retries if needed."""

    budget_limit = extract_budget_limit(state["user_query"])
    estimated_cost, calls = estimate_itinerary_cost(
        state.get("itinerary", ""),
        state["user_query"],
    )

    current_retries = state.get("budget_retries", 0)

    if budget_limit is not None and estimated_cost > budget_limit:
        within_budget = False
        if current_retries < MAX_BUDGET_RETRIES:
            next_retries = current_retries + 1
            feedback = (
                f"REDUCE COST: Estimated total ({estimated_cost:.0f}) exceeds "
                f"the stated budget ({budget_limit:.0f}). Lower accommodation, "
                f"transport, and activity costs to fit within {budget_limit:.0f}."
            )
        else:
            next_retries = current_retries
            feedback = ""
    else:
        within_budget = True
        next_retries = current_retries
        feedback = ""

    return {
        "estimated_cost": estimated_cost,
        "budget_limit": budget_limit,
        "within_budget": within_budget,
        "budget_retries": next_retries,
        "budget_feedback": feedback,
        "messages": [
            AIMessage(
                content=(
                    f"Budget check: estimated={estimated_cost:.0f}, "
                    f"limit={budget_limit if budget_limit is not None else 'none'}, "
                    f"within_budget={within_budget}, retries={next_retries}"
                )
            )
        ],
        "llm_calls": bump_llm_calls(state, count=calls) if calls else 0,
    }


def route_after_budget(state: TravelState) -> str:
    """Loop back to itinerary_agent if over budget with retries remaining."""

    if state.get("budget_feedback"):
        return "itinerary_agent"
    return "final_agent"
