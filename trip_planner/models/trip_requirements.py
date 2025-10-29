"""Trip requirements model."""

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TripType(str, Enum):
    """Type of trip."""

    FAMILY = "family"
    ROMANTIC = "romantic"
    SOLO = "solo"
    BUSINESS = "business"
    ADVENTURE = "adventure"
    RELAXATION = "relaxation"


class TripRequirements(BaseModel):
    """Requirements for a trip gathered from user conversation."""

    destination: str = Field(description="Destination city or country")
    start_date: date = Field(description="Trip start date")
    end_date: date = Field(description="Trip end date")
    trip_type: TripType = Field(description="Type of trip (family, romantic, etc.)")
    budget: float = Field(description="Total budget in USD", gt=0)
    num_travelers: int = Field(description="Number of travelers", gt=0)
    needs_hotels: bool = Field(description="Whether user needs hotel recommendations")
    needs_flights: bool = Field(description="Whether user needs flight recommendations")
    origin: Optional[str] = Field(default=None, description="Origin city for flights")
    preferences: Optional[str] = Field(
        default=None, description="Additional preferences or requirements"
    )

    @property
    def duration_days(self) -> int:
        """Calculate trip duration in days."""
        return (self.end_date - self.start_date).days + 1

    @property
    def flight_budget_percentage(self) -> float:
        """Get percentage of budget allocated to flights."""
        return 0.35 if self.needs_flights else 0.0

    @property
    def hotel_budget_percentage(self) -> float:
        """Get percentage of budget allocated to hotels."""
        return 0.40 if self.needs_hotels else 0.0

    @property
    def activities_budget_percentage(self) -> float:
        """Get percentage of budget allocated to activities and attractions."""
        return 1.0 - self.flight_budget_percentage - self.hotel_budget_percentage
