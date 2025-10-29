"""Complete trip plan model."""

from pydantic import BaseModel, Field

from .recommendations import (
    ActivityRecommendation,
    AttractionRecommendation,
    FlightOption,
    HotelRecommendation,
)
from .trip_requirements import TripRequirements


class TripPlan(BaseModel):
    """Complete trip plan with all recommendations."""

    requirements: TripRequirements = Field(description="Original trip requirements")
    hotels: list[HotelRecommendation] = Field(
        default_factory=list, description="Hotel recommendations"
    )
    outbound_flights: list[FlightOption] = Field(
        default_factory=list, description="Outbound flight options"
    )
    return_flights: list[FlightOption] = Field(
        default_factory=list, description="Return flight options"
    )
    activities: list[ActivityRecommendation] = Field(
        default_factory=list, description="Activity recommendations"
    )
    attractions: list[AttractionRecommendation] = Field(
        default_factory=list, description="Tourist attraction recommendations"
    )
    summary: str = Field(description="Executive summary of the trip plan")

    @property
    def total_estimated_cost(self) -> float:
        """Calculate total estimated cost."""
        hotel_cost = min(
            (h.price_per_night * self.requirements.duration_days for h in self.hotels), default=0
        )
        flight_cost = min((f.price for f in self.outbound_flights), default=0) + min(
            (f.price for f in self.return_flights), default=0
        )
        activity_cost = sum(a.price for a in self.activities)
        attraction_cost = sum(a.price for a in self.attractions)

        return hotel_cost + flight_cost + activity_cost + attraction_cost

    @property
    def within_budget(self) -> bool:
        """Check if plan is within budget."""
        return self.total_estimated_cost <= self.requirements.budget
