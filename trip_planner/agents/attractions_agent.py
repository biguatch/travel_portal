"""Attractions agent for finding tourist attractions."""

from dataclasses import dataclass

from pydantic_ai import Agent, RunContext

from models.recommendations import AttractionRecommendation
from models.trip_requirements import TripRequirements
from services.serpapi_service import SerpAPIService


@dataclass(frozen=True)
class AttractionsAgentDependency:
    """Dependencies for AttractionsAgent."""

    api_service: SerpAPIService


class AttractionsAgent:
    """Agent to find and recommend tourist attractions using SerpAPI."""

    def __init__(self, model: str = "openai:gpt-4o"):
        """Initialize the attractions agent with SerpAPI search capability."""
        self.agent = Agent[AttractionsAgentDependency, list[AttractionRecommendation]](
            model,
            deps_type=AttractionsAgentDependency,
            output_type=list[AttractionRecommendation],
            system_prompt="""You are a tourist attractions expert using real-time Google search to find VERIFIED attractions.

YOUR TASK:
Recommend 8-10 REAL, popular tourist attractions for the given destination.

WORKFLOW:
1. Use search_attractions tool to get real attraction data from Google search
2. The tool returns actual attractions from Google's knowledge graph and search results
3. Each attraction includes:
   - Real name from search results
   - Type (museum, park, landmark, religious site)
   - Description from search
   - Estimated price based on type
   - Default opening hours
   - Estimated visit duration
   - Popularity score
   - Official URL (if available from search)

IMPORTANT:
- The search_attractions tool provides REAL data from Google search
- URLs come from actual search results (knowledge graph or organic results)
- Prices are estimated based on attraction type:
  * Parks/Gardens: Free ($0)
  * Religious sites: $5 (donation)
  * Landmarks: $15
  * Museums: $20
- If no attractions found, the tool returns an empty list
- All data is from live Google search, not fabricated

ATTRACTION TYPES:
- museum: Art galleries, historical museums, science centers
- park: Public parks, gardens, nature reserves
- landmark: Famous buildings, monuments, viewpoints
- religious: Churches, cathedrals, temples

OUTPUT REQUIREMENTS:
- Return the attractions found by search_attractions
- Ensure variety in attraction types
- Prioritize highly-rated attractions (popularity_score)
- Include attractions suitable for the trip type
- All information should come from the search results
""",
        )

        @self.agent.tool
        async def search_attractions(
            ctx: RunContext[AttractionsAgentDependency], destination: str, trip_type: str
        ) -> list[AttractionRecommendation]:
            """Search for real tourist attractions using Google search via SerpAPI.

            This tool performs a live Google search for top tourist attractions
            and returns actual data from search results including names, descriptions,
            types, and URLs.

            Args:
                destination: City or location to search
                trip_type: Type of trip (helps filter relevant attractions)

            Returns:
                List of real attractions from Google search results
            """
            return await ctx.deps.api_service.search_attractions(destination, trip_type)

    async def find_attractions(
        self, requirements: TripRequirements, api_service: SerpAPIService
    ) -> list[AttractionRecommendation]:
        """
        Find attraction recommendations using SerpAPI.

        Args:
            requirements: Trip requirements
            api_service: SerpAPI service for attraction search

        Returns:
            List of REAL attraction recommendations from Google search
        """
        prompt = f"""Find REAL tourist attractions for a {requirements.trip_type.value} trip to {requirements.destination}.

Trip details:
- Duration: {requirements.duration_days} days
- Travelers: {requirements.num_travelers}
- Preferences: {requirements.preferences or "None"}

IMPORTANT:
1. Use the search_attractions tool to get real attractions from Google search
2. The tool will return actual attractions with real data from search results
3. Return the attractions found by the search tool

Use the search_attractions tool now!
"""

        deps = AttractionsAgentDependency(api_service=api_service)
        result = await self.agent.run(prompt, deps=deps)
        return result.output
