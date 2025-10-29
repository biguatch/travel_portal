"""Hotels agent for finding accommodation."""

from pydantic_ai import Agent, RunContext

from models.recommendations import HotelRecommendation
from models.trip_requirements import TripRequirements
from services.serpapi_service import SerpAPIService


class HotelsAgent:
    """Agent to find and recommend hotels."""

    def __init__(self, model: str = "openai:gpt-4o"):
        """Initialize the hotels agent."""
        self.agent = Agent[SerpAPIService, list[HotelRecommendation]](
            model,
            deps_type=SerpAPIService,
            output_type=list[HotelRecommendation],
            system_prompt="""You are a hotel booking expert.
Your task is to find the best hotel options based on the trip requirements.

Use the search_hotels tool to find available hotels.
Consider:
- Budget constraints
- Trip type (luxury for romantic, family-friendly for family trips)
- Location convenience
- Amenities that match trip type
- Guest ratings

Return a curated list of 2-3 best hotel options, sorted by relevance to the trip type.
""",
        )

        @self.agent.tool
        async def search_hotels(
            ctx: RunContext[SerpAPIService],
            destination: str,
            num_travelers: int,
            trip_type: str,
            budget_per_night: float,
        ) -> list[HotelRecommendation]:
            """Search for hotels at the destination."""
            return await ctx.deps.search_hotels(
                destination, num_travelers, trip_type, budget_per_night
            )

    async def find_hotels(
        self, requirements: TripRequirements, api_service: SerpAPIService
    ) -> list[HotelRecommendation]:
        """
        Find hotel recommendations.

        Args:
            requirements: Trip requirements
            api_service: API service for hotel search

        Returns:
            List of hotel recommendations
        """
        # Return empty if hotels not needed
        if not requirements.needs_hotels:
            return []

        # Calculate budget per night
        total_nights = requirements.duration_days - 1 if requirements.duration_days > 1 else 1
        budget_per_night = (
            requirements.budget * requirements.hotel_budget_percentage
        ) / total_nights

        prompt = f"""Find hotels for a {requirements.trip_type.value} trip to {requirements.destination}.
Trip duration: {requirements.duration_days} days
Number of travelers: {requirements.num_travelers}
Budget per night: ${budget_per_night:.2f}
Additional preferences: {requirements.preferences or "None"}
"""

        result = await self.agent.run(prompt, deps=api_service)
        return result.output
