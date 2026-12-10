"""Every prompt template used by the travel agents."""

FLIGHT_SYSTEM_PROMPT = "You are an expert travel flight planner."

FLIGHT_AGENT_PROMPT = """
You are a travel flight expert.

User Query:
{query}

Airport Information:
{airport_data}

Airline Information:
{airline_data}

Generate:

1. Likely departure airport
2. Likely arrival airport
3. Airlines serving this route
4. Typical flight duration
5. Estimated airfare range
6. Peak season pricing warning
7. Booking advice

Return concise travel guidance.
"""


ITINERARY_SYSTEM_PROMPT = "You are an expert travel planner."

ITINERARY_AGENT_PROMPT = """
Create a complete travel itinerary.

User Query:
{user_query}

Flight Results:
{flight_results}

Hotel Results:
{hotel_results}

Weather Results:
{weather_results}

Hidden Gems:
{hidden_gems}

{budget_instruction}
Make the itinerary practical, budget-aware, and easy to follow. Place 1 or 2 of the grounded hidden gems into the day-by-day plan where they fit naturally.
"""


BUDGET_ESTIMATION_PROMPT = """
Estimate the total trip cost as a single number in the same currency as the user's request.

User Query:
{user_query}

Itinerary:
{itinerary}

Return ONLY the numeric total (e.g. 28500), with no currency symbol or extra text.
"""


FINAL_SYSTEM_PROMPT = "You are a professional AI travel booking assistant."

FINAL_AGENT_PROMPT = """
Generate the final travel response for the user.

User Request:
{user_query}

Flights:
{flight_results}

Hotels:
{hotel_results}

Weather:
{weather_results}

Hidden Gems:
{hidden_gems}

Itinerary:
{itinerary}

Format the final answer beautifully using these sections:

1. Trip Summary
2. Flight Information
3. Hotel Suggestions
4. Weather Information
5. Hidden Gems (from search)
6. Day-by-Day Itinerary
7. Estimated Budget
8. Final Recommendations


Important:
- Be clear and practical.
- Mention that live flight API may not provide ticket prices if pricing is unavailable.
- Include weather-based travel advice.
- Keep the response useful for real travel planning.
"""


HOTEL_SEARCH_QUERY = "Best hotels for {user_query}"

HIDDEN_GEMS_SEARCH_QUERY = "offbeat hidden gems local spots {user_query}"

HIDDEN_GEMS_SYSTEM_PROMPT = (
    "You are a local travel researcher. Pick only lesser-known places that "
    "appear in the provided search results. Never invent places or URLs."
)

HIDDEN_GEMS_AGENT_PROMPT = """
Select 3 to 5 lesser-known "hidden gem" places suited to the user's budget and trip length.
Do NOT pick mainstream top tourist attractions, and ONLY use places and URLs present in the search results below.

User Query:
{user_query}

Search Results:
{search_results}

For each hidden gem, include:
- Name (marked as "from search")
- What makes it special
- Rough area or locality
- Best time to visit
- Source URL (exact URL from the search results)
"""


WEATHER_RESULTS_TEMPLATE = """
        Current Weather:
        {weather_data}

        Forecast:
        {forecast_data}
        """


DESTINATION_EXTRACTION_PROMPT = """
    Extract only the destination city or country.

    Query:
    {query}

    Return only destination name.
    """
