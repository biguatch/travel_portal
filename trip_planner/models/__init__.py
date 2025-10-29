"""Models package for trip planner."""

from .trip_requirements import TripRequirements, TripType
from .recommendations import (
    ActivityRecommendation,
    HotelRecommendation,
    FlightOption,
    AttractionRecommendation,
)
from .trip_plan import TripPlan

__all__ = [
    'TripRequirements',
    'TripType',
    'ActivityRecommendation',
    'HotelRecommendation',
    'FlightOption',
    'AttractionRecommendation',
    'TripPlan',
]
