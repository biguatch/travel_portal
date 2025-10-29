"""Orchestrator agent to coordinate all trip planning agents."""

from dataclasses import dataclass

from pydantic_ai import Agent

from models.trip_plan import TripPlan
from models.trip_requirements import TripRequirements
from services.serpapi_service import SerpAPIService

from .activities_agent import ActivitiesAgent
from .attractions_agent import AttractionsAgent
from .flights_agent import FlightsAgent
from .hotels_agent import HotelsAgent


@dataclass(frozen=True)
class OrchestratorDeps:
    """Dependencies for orchestrator agent."""

    api_service: SerpAPIService
    hotels_agent: HotelsAgent
    flights_agent: FlightsAgent
    activities_agent: ActivitiesAgent
    attractions_agent: AttractionsAgent


class OrchestratorAgent:
    """Orchestrator agent to coordinate all specialized agents."""

    def __init__(self, model: str = "openai:gpt-4o"):
        """Initialize the orchestrator agent."""
        self.agent = Agent[None, str](
            model,
            output_type=str,
            system_prompt="""You are the master trip planning coordinator.
Your role is to create engaging executive summaries for trip plans.

Create a cohesive executive summary that:
- Welcomes travelers to their destination
- Acknowledges what services were requested (hotels, flights, etc.)
- Highlights the best recommendations for their trip type
- Notes budget allocation across different services
- Provides helpful tips and creates excitement for their adventure

Be concise but informative. Focus on value and experience. Make it personal and engaging.
""",
        )

    async def create_trip_plan(
        self,
        requirements: TripRequirements,
        api_service: SerpAPIService,
        hotels_agent: HotelsAgent,
        flights_agent: FlightsAgent,
        activities_agent: ActivitiesAgent,
        attractions_agent: AttractionsAgent,
    ) -> TripPlan:
        """
        Create a complete trip plan by coordinating all agents.

        Args:
            requirements: Trip requirements
            api_service: API service for searches
            hotels_agent: Hotels agent instance
            flights_agent: Flights agent instance
            activities_agent: Activities agent instance
            attractions_agent: Attractions agent instance

        Returns:
            Complete trip plan
        """
        deps = OrchestratorDeps(
            api_service=api_service,
            hotels_agent=hotels_agent,
            flights_agent=flights_agent,
            activities_agent=activities_agent,
            attractions_agent=attractions_agent,
        )

        # Gather all recommendations directly (not using tools to avoid serialization issues)
        hotels = await deps.hotels_agent.find_hotels(requirements, api_service)
        flights_dict = await deps.flights_agent.find_flights(requirements, api_service)
        activities = await deps.activities_agent.find_activities(requirements, api_service)
        attractions = await deps.attractions_agent.find_attractions(requirements, api_service)

        # Create context for the orchestrator to generate summary
        hotels_info = f"{len(hotels)} hotel options found" if hotels else "No hotels requested"
        flights_info = (
            f"{len(flights_dict.get('outbound', []))} flight options found"
            if flights_dict.get("outbound")
            else "No flights requested"
        )
        activities_info = f"{len(activities)} activities recommended"
        attractions_info = f"{len(attractions)} attractions recommended"

        prompt = f"""Create a comprehensive executive summary for a trip plan with the following details:

Trip Requirements:
- Destination: {requirements.destination}
- Dates: {requirements.start_date} to {requirements.end_date} ({requirements.duration_days} days)
- Trip Type: {requirements.trip_type.value}
- Budget: ${requirements.budget}
- Travelers: {requirements.num_travelers}
- Needs Hotels: {"Yes" if requirements.needs_hotels else "No"}
- Needs Flights: {"Yes" if requirements.needs_flights else "No"}
- Origin: {requirements.origin or "Not specified"}
- Preferences: {requirements.preferences or "None"}

What was found:
- Hotels: {hotels_info}
- Flights: {flights_info}
- Activities: {activities_info}
- Attractions: {attractions_info}

Create an engaging executive summary that:
- Welcomes them to {requirements.destination}
- Acknowledges what services were requested
- Highlights the best recommendations for their {requirements.trip_type.value} trip
- Mentions budget allocation (hotels: {int(requirements.hotel_budget_percentage * 100)}%, flights: {int(requirements.flight_budget_percentage * 100)}%, activities/attractions: {int(requirements.activities_budget_percentage * 100)}%)
- Provides helpful tips and enthusiasm for their adventure
"""

        # Run the orchestrator agent to create summary
        result = await self.agent.run(prompt)

        # Create the trip plan
        trip_plan = TripPlan(
            requirements=requirements,
            hotels=hotels,
            outbound_flights=flights_dict.get("outbound", []),
            return_flights=flights_dict.get("return", []),
            activities=activities,
            attractions=attractions,
            summary=result.output,
        )

        return trip_plan
