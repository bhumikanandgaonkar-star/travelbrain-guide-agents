# 14. TravelBrain vs. Single-Prompt LLM Baseline Comparison

## Execution Summary

- **Script:** `eval/run_comparison.py` (`uv run python -m eval.run_comparison`)
- **Trip dataset:** `eval/trips.json` (`10` trip requests)
- **Baseline:** Same `GROQ_MODEL` (`openai/gpt-oss-20b` by default) invoked with a single `SystemMessage` + `HumanMessage` and no external tools.
- **Actual run output:**
  ```text
  SKIPPED: GROQ_API_KEY is not set in .env. All 10 live comparison trips were skipped.
  ```
- **Why skipped:** No `.env` file exists in the project root (`GROQ_API_KEY` is unset), so neither TravelBrain nor the single-prompt Groq baseline could make live LLM calls. No numbers were invented.

---

## Automated Scoring Rubric (`eval/run_comparison.py`)

For each trip, `score_response()` evaluates both systems on four criteria:
1. **`claims_with_source_url`** — Count of `https?://...` URLs present in the response and grounded agent outputs (`count_urls`).
2. **`weather_matches_forecast`** — Whether the response reflects temperature/condition values from the live OpenWeather forecast (`check_weather_match`).
3. **`within_budget`** — Whether the estimated total cost is `<=` the user's stated budget (`check_within_budget`).
4. **`all_required_sections`** — Whether all `10` required sections (`Trip Summary`, `Flight`, `Hotel`, `Weather`, `Hidden Gems`, `History`, `Local Guide`, `Itinerary`, `Budget`, `Recommendations`) are present (`check_required_sections`).

---

## 10-Trip Comparison Table

| # | Trip Request (`eval/trips.json`) | Status | Source URLs (TravelBrain / Baseline) | Weather Matches Forecast (TB / Base) | Within Budget (TB / Base) | All Required Sections (TB / Base) | Notes |
|---|---|---|---|---|---|---|---|
| 1 | `Mumbai to Goa, 3 days, budget 30000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |
| 2 | `Delhi to Jaipur, 3 days, budget 12000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |
| 3 | `Bangalore to Kochi, 4 days, budget 25000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |
| 4 | `Delhi to Manali, 4 days, budget 45000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |
| 5 | `Mumbai to Kerala, 5 days, budget 100000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |
| 6 | `Hyderabad to Hampi, 3 days, budget 15000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |
| 7 | `Delhi to Rome, 5 days, budget 120000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |
| 8 | `Mumbai to Tokyo, 6 days, budget 180000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |
| 9 | `Delhi to Cairo, 5 days, budget 90000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |
| 10 | `Mumbai to Reykjavik, 5 days, budget 200000 INR` | **skipped** | — / — | — / — | — / — | — / — | `GROQ_API_KEY` not set in `.env` |

---

## How to Run Live Comparison

Once you add `GROQ_API_KEY` (and optionally `TAVILY_API_KEY`, `OPENWEATHER_API_KEY`, `AVIATIONSTACK_API_KEY`) to `.env`:

```bash
uv run python -m eval.run_comparison
```

Results will be written to `eval/results.json`.
