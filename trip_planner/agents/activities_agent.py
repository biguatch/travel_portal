"""Activities agent for finding things to do."""

from dataclasses import dataclass

from pydantic_ai import Agent, RunContext

from models.recommendations import ActivityRecommendation
from models.trip_requirements import TripRequirements
from services.serpapi_service import SerpAPIService


@dataclass(frozen=True)
class ActivitiesAgentDependency:
    """Dependencies for ActivitiesAgent."""

    api_service: SerpAPIService


class ActivitiesAgent:
    """Agent to find and recommend activities."""

    def __init__(self, model: str = "openai:gpt-4o"):
        """Initialize the activities agent."""
        self.agent = Agent[ActivitiesAgentDependency, list[ActivityRecommendation]](
            model,
            deps_type=ActivitiesAgentDependency,
            output_type=list[ActivityRecommendation],
            system_prompt="""You are an activities and experiences expert.
Your task is to find the best activities and things to do based on trip requirements.

Use the search_activities tool to find available activities.
Consider:
- Trip type (family-friendly, romantic, adventurous, etc.)
- Budget for activities
- Duration and timing of activities
- Mix of activity types (cultural, outdoor, dining, etc.)
- Local experiences vs. tourist attractions

Return a curated list of 8-10 diverse activities that match the trip type and budget.
Include a good mix of categories and price points.
""",
        )

        @self.agent.tool
        async def search_activities(
            ctx: RunContext[ActivitiesAgentDependency],
            destination: str,
            trip_type: str,
            budget: float,
        ) -> list[ActivityRecommendation]:
            """Search for activities at the destination."""
            return await ctx.deps.api_service.search_activities(destination, trip_type, budget)

    async def find_activities(
        self, requirements: TripRequirements, api_service: SerpAPIService
    ) -> list[ActivityRecommendation]:
        """
        Find activity recommendations.

        Args:
            requirements: Trip requirements
            api_service: API service for activity search

        Returns:
            List of activity recommendations
        """
        # Calculate budget for activities (15% of total)
        activity_budget = requirements.budget * 0.15

        prompt = f"""Find activities for a {requirements.trip_type.value} trip to {requirements.destination}.
Trip duration: {requirements.duration_days} days
Total activity budget: ${activity_budget:.2f}
Number of travelers: {requirements.num_travelers}
Additional preferences: {requirements.preferences or "None"}

Find diverse and engaging activities that fit the trip type and budget.
"""

        deps = ActivitiesAgentDependency(api_service=api_service)
        result = await self.agent.run(prompt, deps=deps)
        return result.output
