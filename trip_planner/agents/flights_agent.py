"""Flights agent for finding flight options."""

from dataclasses import dataclass
from datetime import datetime

from pydantic_ai import Agent, RunContext

from models.recommendations import FlightOption
from models.trip_requirements import TripRequirements
from services.serpapi_service import SerpAPIService


@dataclass(frozen=True)
class FlightsAgentDependency:
    """Dependencies for FlightsAgent."""

    api_service: SerpAPIService


class FlightsAgent:
    """Agent to find and recommend flights."""

    def __init__(self, model: str = "openai:gpt-4o"):
        """Initialize the flights agent."""
        self.agent = Agent[FlightsAgentDependency, dict[str, list[FlightOption]]](
            model,
            deps_type=FlightsAgentDependency,
            output_type=dict[str, list[FlightOption]],
            system_prompt="""You are a flight booking expert.
Your task is to find the best flight options based on trip requirements.

Use the search_flights tool to find available flights for both outbound and return journeys.
Consider:
- Budget constraints (aim to use ~30-40% of total budget for flights)
- Flight duration and number of stops
- Departure and arrival times
- Price vs. convenience trade-offs

Return a dictionary with 'outbound' and 'return' keys, each containing 2-3 best flight options.
Sort by a balance of price and convenience (prefer non-stop or fewer stops).
""",
        )

        @self.agent.tool
        async def search_flights(
            ctx: RunContext[FlightsAgentDependency],
            origin: str,
            destination: str,
            departure_date: str,
            is_return: bool = False,
        ) -> list[FlightOption]:
            """Search for flights between origin and destination."""
            departure_dt = datetime.fromisoformat(departure_date)
            return await ctx.deps.api_service.search_flights(
                origin, destination, departure_dt, is_return
            )

    async def find_flights(
        self, requirements: TripRequirements, api_service: SerpAPIService
    ) -> dict[str, list[FlightOption]]:
        """
        Find flight recommendations.

        Args:
            requirements: Trip requirements
            api_service: API service for flight search

        Returns:
            Dictionary with 'outbound' and 'return' flight options
        """
        # Return empty if flights not needed or no origin provided
        if not requirements.needs_flights or not requirements.origin:
            return {"outbound": [], "return": []}

        flight_budget = requirements.budget * requirements.flight_budget_percentage

        prompt = f"""Find flights for a trip from {requirements.origin} to {requirements.destination}.
Outbound date: {requirements.start_date.isoformat()}
Return date: {requirements.end_date.isoformat()}
Number of travelers: {requirements.num_travelers}
Total flight budget: ${flight_budget:.2f}
Trip type: {requirements.trip_type.value}

Search for both outbound and return flights. Prioritize good value and convenience.
"""

        deps = FlightsAgentDependency(api_service=api_service)
        result = await self.agent.run(prompt, deps=deps)
        return result.output
