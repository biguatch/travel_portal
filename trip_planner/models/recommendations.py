"""Recommendation models for various trip components."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ActivityRecommendation(BaseModel):
    """Activity or thing to do at destination."""

    name: str = Field(description="Activity name")
    description: str = Field(description="Detailed description")
    price: float = Field(description="Estimated price in USD", ge=0)
    duration_hours: float = Field(description="Duration in hours", gt=0)
    category: str = Field(description="Category (e.g., outdoor, cultural, dining)")
    best_time: Optional[str] = Field(default=None, description="Best time to do this activity")
    url: Optional[str] = Field(default=None, description="Website or booking URL for the activity")


class HotelRecommendation(BaseModel):
    """Hotel accommodation recommendation."""

    name: str = Field(description="Hotel name")
    location: str = Field(description="Hotel location/address")
    price_per_night: float = Field(description="Price per night in USD", ge=0)
    rating: float = Field(description="Hotel rating (1-5)", ge=1, le=5)
    amenities: list[str] = Field(default_factory=list, description="List of amenities")
    description: str = Field(description="Hotel description")


class FlightOption(BaseModel):
    """Flight option recommendation."""

    airline: str = Field(description="Airline name")
    flight_number: str = Field(description="Flight number")
    departure_airport: str = Field(description="Departure airport code")
    arrival_airport: str = Field(description="Arrival airport code")
    departure_time: datetime = Field(description="Departure datetime")
    arrival_time: datetime = Field(description="Arrival datetime")
    price: float = Field(description="Ticket price in USD", ge=0)
    stops: int = Field(description="Number of stops", ge=0, default=0)

    @property
    def duration_hours(self) -> float:
        """Calculate flight duration in hours."""
        delta = self.arrival_time - self.departure_time
        return delta.total_seconds() / 3600


class AttractionRecommendation(BaseModel):
    """Tourist attraction recommendation."""

    name: str = Field(description="Attraction name")
    type: str = Field(description="Type (e.g., museum, landmark, park)")
    description: str = Field(description="Detailed description")
    price: float = Field(description="Entry price in USD", ge=0)
    opening_hours: str = Field(description="Operating hours")
    estimated_visit_duration: float = Field(description="Estimated visit duration in hours", gt=0)
    popularity_score: float = Field(description="Popularity score (1-10)", ge=1, le=10)
    url: Optional[str] = Field(
        default=None, description="Website or information URL for the attraction"
    )
