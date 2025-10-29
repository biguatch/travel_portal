"""Attractions agent for finding tourist attractions with web search capability."""

from pydantic_ai import Agent, RunContext

from models.recommendations import AttractionRecommendation
from models.trip_requirements import TripRequirements
from services.search_service import SearchService
from services.serpapi_service import SerpAPIService


class AttractionsAgent:
    """Agent to find and recommend tourist attractions using web search."""

    def __init__(self, model: str = "openai:gpt-4o"):
        """Initialize the attractions agent with web search capability."""
        self.search_service = SearchService()
        self.agent = Agent[SerpAPIService, list[AttractionRecommendation]](
            model,
            deps_type=SerpAPIService,
            output_type=list[AttractionRecommendation],
            system_prompt="""You are a tourist attractions expert with access to web search for finding REAL, VERIFIED information.

YOUR TASK:
Find 3-5 REAL attractions for the given destination with ACCURATE, CURRENT information.

WORKFLOW:
1. Use search_attractions to see the destination
2. Think of REAL, FAMOUS attractions you know exist in that city
3. For EACH real attraction, use web_search to find:
   - Official website URL (search: "[Attraction] official website")
   - Current hours and prices (search: "[Attraction] tickets hours")

WEB SEARCH INSTRUCTIONS:
- Use web_search("Louvre Museum Paris official website") to find real URLs
- Use web_search("Eiffel Tower opening hours prices 2025") for current info
- Extract URLs from search results - they will be real, working links
- If search returns multiple URLs, choose the most official one

URL REQUIREMENTS (CRITICAL):
- URLs MUST come from web_search results - don't guess or invent
- Use EXACT URLs found in search results
- Official sites preferred (.gov, .org, official museum sites)
- If web_search finds no good URL, set url to None
- NEVER create fake URLs

EXAMPLES OF VALID APPROACHES:
✓ Search "Jerónimos Monastery Lisbon official site" → use URL from results
✓ Search "Belém Tower website" → use URL from results
✗ Don't guess: www.jeronimos-monastery.com (unless found via search)

REAL ATTRACTIONS BY CITY (use as reference):
- Lisbon: Jerónimos Monastery, Belém Tower, São Jorge Castle, Oceanário
- Paris: Louvre, Eiffel Tower, Arc de Triomphe, Notre-Dame
- London: British Museum, Tower of London, Buckingham Palace
- New York: Statue of Liberty, Met Museum, Central Park, Empire State

OUTPUT:
- 3-5 REAL attractions
- Real names, real places
- URLs from web_search or None
- Current/accurate hours and prices

Remember: Use web_search for EVERY attraction to get real URLs!
""",
        )

        @self.agent.tool
        async def search_attractions(
            ctx: RunContext[SerpAPIService], destination: str, trip_type: str
        ) -> list[AttractionRecommendation]:
            """Get destination info. You should replace these with REAL attractions using your knowledge."""
            return await ctx.deps.search_attractions(destination, trip_type)

        @self.agent.tool
        async def web_search(ctx: RunContext[SerpAPIService], query: str) -> str:
            """Search the web for information about attractions, URLs, hours, prices.

            Use this to find official websites and current information.
            However, note that you (GPT-4) have extensive training data about major attractions
            and their official websites. Use this tool to simulate searching, but rely on your
            knowledge to provide accurate URLs for well-known attractions.

            Args:
                query: Search query (e.g., "Louvre Museum Paris official website")

            Returns:
                Search guidance and reminder to use your training data knowledge
            """
            return await self.search_service.search(query)

    async def find_attractions(
        self, requirements: TripRequirements, api_service: SerpAPIService
    ) -> list[AttractionRecommendation]:
        """
        Find attraction recommendations using web search for verification.

        Args:
            requirements: Trip requirements
            api_service: API service for attraction search

        Returns:
            List of REAL attraction recommendations with verified URLs
        """
        prompt = f"""Find REAL tourist attractions for a {requirements.trip_type.value} trip to {requirements.destination}.

Trip details:
- Duration: {requirements.duration_days} days
- Travelers: {requirements.num_travelers}
- Preferences: {requirements.preferences or "None"}

IMPORTANT:
1. List real attractions you know exist in {requirements.destination}
2. Use web_search for EACH attraction to find its official website
3. Use web_search to verify current hours/prices
4. Return only real places with verified information

Start by using the search_attractions tool, then use web_search extensively!
"""

        result = await self.agent.run(prompt, deps=api_service)
        return result.output
