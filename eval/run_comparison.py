"""
Compare TravelBrain against a single-prompt Groq LLM baseline on 10 trip requests.

Run with:
    uv run python -m eval.run_comparison
"""

import json
from pathlib import Path
import re
import time

from langchain_core.messages import HumanMessage, SystemMessage

from src.graph.runner import run_travel_agent
from src.agents.budget_agent import _parse_first_number, extract_budget_limit
from src.clients.llm import get_llm
from src.config.session import resolve_groq_api_key

EVAL_DIR = Path(__file__).resolve().parent
TRIPS_PATH = EVAL_DIR / "trips.json"
RESULTS_PATH = EVAL_DIR / "results.json"

REQUIRED_SECTION_KEYWORDS = [
    "trip summary",
    "flight",
    "hotel",
    "weather",
    "hidden gems",
    "history",
    "local guide",
    "itinerary",
    "budget",
    "recommendations",
]

BASELINE_SYSTEM_PROMPT = (
    "You are a helpful AI travel planner. Answer the user's trip request in one "
    "complete response with Trip Summary, Flight Information, Hotel Suggestions, "
    "Weather Information, Hidden Gems, History & Stories, Local Guide, "
    "Day-by-Day Itinerary, Estimated Budget, and Final Recommendations."
)

URL_RE = re.compile(r"https?://[^\s)\]>\"']+", re.IGNORECASE)


def count_urls(text: str) -> int:
    return len(URL_RE.findall(text or ""))


def check_required_sections(text: str) -> tuple[int, int, bool]:
    lower = (text or "").lower()
    found = sum(1 for kw in REQUIRED_SECTION_KEYWORDS if kw in lower)
    return found, len(REQUIRED_SECTION_KEYWORDS), found == len(REQUIRED_SECTION_KEYWORDS)


def check_weather_match(answer: str, weather_results: str) -> bool | None:
    """Return True if answer reflects real weather temperature/condition, None if no real forecast."""

    if not weather_results or "unavailable" in weather_results.lower():
        return None
    temps = re.findall(r"temperature_c['\"]?:\s*([\d.]+)", weather_results)
    conds = re.findall(r"condition['\"]?:\s*['\"]([^'\"]+)['\"]", weather_results)
    answer_lower = (answer or "").lower()
    temp_hit = any(t.split(".")[0] in answer_lower for t in temps)
    cond_hit = any(c.lower() in answer_lower for c in conds)
    return temp_hit or cond_hit


def check_within_budget(answer: str, query: str, state_within: bool | None = None) -> bool | None:
    if state_within is not None:
        return state_within
    limit = extract_budget_limit(query)
    if limit is None:
        return None
    m = re.search(r"(?:total|estimated\s+budget|estimated\s+cost)[^\d]{0,30}([\d,]+)", answer or "", re.IGNORECASE)
    if not m:
        return None
    est = _parse_first_number(m.group(1))
    return (est <= limit) if est is not None else None


def score_response(
    answer: str,
    query: str,
    weather_results: str = "",
    extra_text: str = "",
    state_within_budget: bool | None = None,
) -> dict:
    combined = f"{answer}\n{extra_text}".strip()
    sec_found, sec_total, all_sec = check_required_sections(answer)
    return {
        "claims_with_source_url": count_urls(combined),
        "weather_matches_forecast": check_weather_match(answer, weather_results),
        "within_budget": check_within_budget(answer, query, state_within_budget),
        "sections_present": f"{sec_found}/{sec_total}",
        "all_required_sections": all_sec,
    }


def run_single_prompt_baseline(query: str) -> tuple[str, float]:
    t0 = time.perf_counter()
    resp = get_llm().invoke([
        SystemMessage(content=BASELINE_SYSTEM_PROMPT),
        HumanMessage(content=query),
    ])
    return resp.content, round(time.perf_counter() - t0, 2)


def main() -> int:
    trips = json.loads(TRIPS_PATH.read_text(encoding="utf-8"))

    if not resolve_groq_api_key():
        print(
            "SKIPPED: GROQ_API_KEY is not set in .env. "
            f"All {len(trips)} live comparison trips were skipped."
        )
        return 0

    rows = []
    for trip in trips:
        query = trip["query"]
        t0 = time.perf_counter()
        tb_out = run_travel_agent(query)
        tb_sec = round(time.perf_counter() - t0, 2)

        tb_extra = "\n".join([
            tb_out.get("hidden_gems", ""),
            tb_out.get("history_stories", ""),
            tb_out.get("local_guide", ""),
        ])
        tb_score = score_response(
            tb_out["answer"],
            query,
            weather_results=tb_out.get("weather_results", ""),
            extra_text=tb_extra,
            state_within_budget=tb_out.get("within_budget"),
        )

        base_ans, base_sec = run_single_prompt_baseline(query)
        base_score = score_response(
            base_ans,
            query,
            weather_results=tb_out.get("weather_results", ""),
        )

        rows.append({
            "id": trip["id"],
            "destination": trip["destination"],
            "query": query,
            "travelbrain": {"latency_s": tb_sec, **tb_score},
            "baseline": {"latency_s": base_sec, **base_score},
        })

    RESULTS_PATH.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"Saved {len(rows)} comparison results to {RESULTS_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
