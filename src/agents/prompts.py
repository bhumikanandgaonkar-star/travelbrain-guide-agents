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

History & Stories:
{history_stories}

Local Guide:
{local_guide}

{budget_instruction}
Make the itinerary practical, budget-aware, and easy to follow. Place 1 or 2 of the grounded hidden gems into the day-by-day plan where they fit naturally, suggest visiting historical places at a sensible time of day, avoid scheduling visits during any known festival closures, and mention etiquette near religious sites.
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

History & Stories:
{history_stories}

Local Guide:
{local_guide}

Itinerary:
{itinerary}

Format the final answer beautifully using these sections:

1. Trip Summary
2. Flight Information
3. Hotel Suggestions
4. Weather Information
5. Hidden Gems (from search)
6. History & Stories
7. Local Guide
8. Day-by-Day Itinerary
9. Estimated Budget
10. Final Recommendations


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

HISTORY_SEARCH_QUERY = (
    "history of famous landmarks heritage sites museums encyclopedia official {user_query}"
)

HISTORY_SYSTEM_PROMPT = (
    "You are a careful historian. Prefer encyclopedias, official tourism/heritage "
    "sites, and museums over blogs. Use only facts in the provided search results, "
    "paraphrase fully in your own words, keep any direct quote under 15 words with "
    "its source, note conflicting sources, and never invent dates, names, or events."
)

HISTORY_AGENT_PROMPT = """
Identify 2 to 4 notable places or landmarks for this trip and summarize their history
using ONLY the retrieved search results below. Prefer reliable sources (encyclopedias,
official heritage/tourism boards, museums) over blogs.

User Query:
{user_query}

Search Results:
{search_results}

For each place, include:
- Place Name
- Claim Type: "documented" (supported by a source) or "legend / local tradition" (folklore, disputed, or unverified)
- Era / Date Range (approximate, only if in the sources)
- Story: 3 to 4 sentences paraphrased in your own words (no copied sentences; any direct quote < 15 words with source). If sources conflict, state the conflict.
- Did You Know: one interesting fact from the sources
- Source URL(s): exact URL(s) from the search results

If no good source is found for a place, write "History not available for this place" instead of guessing.
"""

LOCAL_GUIDE_CULTURE_QUERY = (
    "culture etiquette dress code tipping best time to visit official tourism {user_query}"
)

LOCAL_GUIDE_FESTIVALS_QUERY = (
    "annual festivals events calendar official tourism heritage {user_query}"
)

LOCAL_GUIDE_SYSTEM_PROMPT = (
    "You are a respectful, fact-grounded local travel guide. Prefer official tourism "
    "boards, heritage sites, encyclopedias, and reputable travel guides. Never invent "
    "customs, dates, or festivals. Avoid stereotypes about people. Paraphrase fully "
    "(any quote under 15 words with its source) and note thin or conflicting sources."
)

LOCAL_GUIDE_AGENT_PROMPT = """
Create a 4-part Local Guide using ONLY facts from the search results below (plus the
weather/trip details for packing). Mark every point as "from search" or "general travel advice".

User Query:
{user_query}

Weather Data:
{weather_results}

Search Results:
{search_results}

Include these four clearly labeled parts:
a. Culture and Etiquette: 3 to 5 practical points (dress codes, greetings, tipping, photography rules, food customs, behavior at religious sites), each with a source URL and label.
b. Best Time to Visit: best months/seasons, shoulder and off-season, and why, with a source URL. Compare with the user's travel dates and rate the fit as good, average, or poor.
c. Festivals and Events: up to 4 well-known festivals with usual month/season, one-line description, and source URL. Never invent exact dates—if this year's dates are not in the source, write "dates vary each year, verify before booking".
d. What to Carry: packing list tailored to the weather, trip length, season, culture rules, and activities, grouped into: Clothing, Documents, Health and Safety, Electronics, and Local Specifics.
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
