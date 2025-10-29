"""SerpAPI service for real-time search functionality."""

import logging
from datetime import datetime
from typing import Optional

import serpapi

from models.recommendations import (
    ActivityRecommendation,
    AttractionRecommendation,
    FlightOption,
    HotelRecommendation,
)
from services.serpapi_config import SerpAPIConfig

logger = logging.getLogger(__name__)


class SerpAPIService:
    """Service for real-time search using Google SerpAPI."""

    def __init__(self, config: Optional[SerpAPIConfig] = None):
        """
        Initialize the SerpAPI service.

        Args:
            config: SerpAPI configuration. If None, loads from environment.
        """
        self.config = config or SerpAPIConfig.from_env()
        self.client = serpapi.Client(api_key=self.config.api_key)

    async def search_hotels(
        self, destination: str, num_travelers: int, trip_type: str, budget_per_night: float
    ) -> list[HotelRecommendation]:
        """
        Search for hotels using Google Hotels API.

        Args:
            destination: Destination city/location
            num_travelers: Number of travelers
            trip_type: Type of trip (family, romantic, adventure, etc.)
            budget_per_night: Maximum budget per night

        Returns:
            List of hotel recommendations
        """
        try:
            logger.info(f"Searching hotels in {destination} for {num_travelers} travelers")

            # Prepare search parameters
            params = {
                "engine": "google_hotels",
                "q": f"hotels in {destination}",
                "adults": str(num_travelers),
                "currency": self.config.default_currency,
                "hl": self.config.default_language,
                "gl": "us",
            }

            # Execute search
            results = self.client.search(params)

            # Parse and transform results
            hotels = []
            properties = results.get("properties", [])

            for prop in properties[: self.config.max_results_per_search]:
                try:
                    # Extract price
                    price = None
                    if "rate_per_night" in prop:
                        rate_info = prop["rate_per_night"]
                        if "extracted_lowest" in rate_info:
                            price = float(rate_info["extracted_lowest"])
                        elif "lowest" in rate_info:
                            # Try to extract numeric value from string like "$250"
                            price_str = rate_info["lowest"].replace("$", "").replace(",", "")
                            try:
                                price = float(price_str)
                            except ValueError:
                                continue

                    # Skip if no price or exceeds budget
                    if price is None or price > budget_per_night:
                        continue

                    # Extract location
                    location = prop.get("gps_coordinates", {}).get("address", "")
                    if not location and "description" in prop:
                        location = destination

                    # Extract amenities
                    amenities = []
                    if "amenities" in prop:
                        amenities = [
                            amenity.get("name", "") for amenity in prop.get("amenities", [])
                        ][:5]

                    # Create hotel recommendation
                    hotel = HotelRecommendation(
                        name=prop.get("name", "Unknown Hotel"),
                        location=location or destination,
                        price_per_night=price,
                        rating=float(prop.get("overall_rating", 0.0)),
                        amenities=amenities or ["WiFi", "Air Conditioning"],
                        description=prop.get("description", "")[:200] or "Hotel accommodation",
                    )
                    hotels.append(hotel)

                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Error parsing hotel property: {e}")
                    continue

            logger.info(f"Found {len(hotels)} hotels within budget")
            return hotels

        except Exception as e:
            logger.error(f"Error searching hotels: {e}")
            return []

    async def search_flights(
        self, origin: str, destination: str, departure_date: datetime, is_return: bool = False
    ) -> list[FlightOption]:
        """
        Search for flights using Google Flights API.

        Args:
            origin: Origin airport code or city
            destination: Destination airport code or city
            departure_date: Departure date
            is_return: Whether to search for return flights

        Returns:
            List of flight options
        """
        try:
            logger.info(f"Searching flights from {origin} to {destination}")

            # Convert city names to airport codes (simplified - in production use proper mapping)
            origin_code = origin[:3].upper() if len(origin) >= 3 else origin.upper()
            dest_code = destination[:3].upper() if len(destination) >= 3 else destination.upper()

            # Prepare search parameters
            params = {
                "engine": "google_flights",
                "departure_id": origin_code,
                "arrival_id": dest_code,
                "outbound_date": departure_date.strftime("%Y-%m-%d"),
                "currency": self.config.default_currency,
                "hl": self.config.default_language,
                "type": "1" if is_return else "2",  # 1=round-trip, 2=one-way
            }

            # Execute search
            results = self.client.search(params)

            # Parse and transform results
            flights = []
            best_flights = results.get("best_flights", [])
            other_flights = results.get("other_flights", [])
            all_flights = best_flights + other_flights

            for flight_data in all_flights[: self.config.max_results_per_search]:
                try:
                    # Each flight can have multiple legs
                    first_leg = flight_data.get("flights", [{}])[0]

                    # Extract departure and arrival times
                    dep_time_str = first_leg.get("departure_airport", {}).get("time")
                    arr_time_str = first_leg.get("arrival_airport", {}).get("time")

                    if not dep_time_str or not arr_time_str:
                        continue

                    # Parse times (format: "2025-10-29 08:00")
                    try:
                        dep_time = datetime.strptime(
                            f"{departure_date.strftime('%Y-%m-%d')} {dep_time_str}",
                            "%Y-%m-%d %H:%M",
                        )
                        arr_time = datetime.strptime(
                            f"{departure_date.strftime('%Y-%m-%d')} {arr_time_str}",
                            "%Y-%m-%d %H:%M",
                        )
                    except ValueError:
                        # Fallback to simpler time parsing
                        dep_time = departure_date.replace(hour=8, minute=0)
                        arr_time = departure_date.replace(hour=12, minute=0)

                    # Create flight option
                    flight = FlightOption(
                        airline=first_leg.get("airline", "Unknown"),
                        flight_number=first_leg.get("flight_number", "N/A"),
                        departure_airport=first_leg.get("departure_airport", {}).get(
                            "id", origin_code
                        ),
                        arrival_airport=first_leg.get("arrival_airport", {}).get("id", dest_code),
                        departure_time=dep_time,
                        arrival_time=arr_time,
                        price=float(flight_data.get("price", 0)),
                        stops=len(flight_data.get("flights", [])) - 1,
                    )
                    flights.append(flight)

                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Error parsing flight: {e}")
                    continue

            logger.info(f"Found {len(flights)} flight options")
            return flights

        except Exception as e:
            logger.error(f"Error searching flights: {e}")
            return []

    async def search_activities(
        self, destination: str, trip_type: str, budget: float
    ) -> list[ActivityRecommendation]:
        """
        Search for activities using Google Events API.

        Args:
            destination: Destination city/location
            trip_type: Type of trip (family, romantic, adventure, etc.)
            budget: Maximum budget for activities

        Returns:
            List of activity recommendations
        """
        try:
            logger.info(f"Searching {trip_type} activities in {destination}")

            # Prepare search query based on trip type
            query_map = {
                "family": f"family activities things to do in {destination}",
                "romantic": f"romantic activities couples things to do in {destination}",
                "adventure": f"adventure activities outdoor things to do in {destination}",
                "solo": f"solo travel activities things to do in {destination}",
                "business": f"business networking events in {destination}",
                "relaxation": f"spa relaxation wellness activities in {destination}",
            }
            query = query_map.get(trip_type.lower(), f"activities things to do in {destination}")

            # Prepare search parameters
            params = {
                "engine": "google_events",
                "q": query,
                "hl": self.config.default_language,
                "gl": "us",
            }

            # Execute search
            results = self.client.search(params)

            # Parse and transform results
            activities = []
            events_results = results.get("events_results", [])

            for event in events_results[: self.config.max_results_per_search]:
                try:
                    # Extract price (default to reasonable amount if not specified)
                    price_str = event.get("ticket_info", [{}])[0].get("price", "$50")
                    try:
                        price = float(price_str.replace("$", "").replace(",", "").split()[0])
                    except (ValueError, IndexError):
                        price = 50.0  # Default price

                    # Skip if exceeds budget
                    if price > budget:
                        continue

                    # Determine category based on trip type and event info
                    category_map = {
                        "family": "family",
                        "romantic": "romantic",
                        "adventure": "outdoor",
                        "solo": "cultural",
                        "business": "business",
                        "relaxation": "wellness",
                    }
                    category = category_map.get(trip_type.lower(), "cultural")

                    # Determine best time
                    date_info = event.get("date", {})
                    when = date_info.get("when", "")
                    best_time = "Morning"
                    if "evening" in when.lower() or "night" in when.lower():
                        best_time = "Evening"
                    elif "afternoon" in when.lower():
                        best_time = "Afternoon"

                    # Extract URL - check multiple possible fields
                    url = event.get("link") or event.get("url") or event.get("website")

                    # Create activity recommendation
                    activity = ActivityRecommendation(
                        name=event.get("title", "Local Activity"),
                        description=event.get("description", "Enjoy this local activity")[:200],
                        price=price,
                        duration_hours=3.0,  # Default duration
                        category=category,
                        best_time=best_time,
                        url=url,
                    )
                    activities.append(activity)

                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Error parsing activity: {e}")
                    continue

            logger.info(f"Found {len(activities)} activities within budget")
            return activities

        except Exception as e:
            logger.error(f"Error searching activities: {e}")
            return []

    async def search_attractions(
        self, destination: str, trip_type: str
    ) -> list[AttractionRecommendation]:
        """
        Search for attractions using Google Top Sights API.

        Args:
            destination: Destination city/location
            trip_type: Type of trip (for filtering)

        Returns:
            List of attraction recommendations
        """
        try:
            logger.info(f"Searching attractions in {destination}")

            # Prepare search parameters
            params = {
                "engine": "google",
                "q": f"top tourist attractions in {destination}",
                "hl": self.config.default_language,
                "gl": "us",
            }

            # Execute search
            results = self.client.search(params)

            # Parse and transform results
            attractions = []

            # Check for top sights in knowledge graph
            knowledge_graph = results.get("knowledge_graph", {})
            top_sights = knowledge_graph.get("top_sights", {}).get("sights", [])

            for sight in top_sights[: self.config.max_results_per_search]:
                try:
                    # Extract price (many attractions are free or have nominal fees)
                    price = 15.0  # Default price for ticketed attractions

                    # Extract type
                    attraction_type = "landmark"
                    title_lower = sight.get("title", "").lower()
                    if "museum" in title_lower:
                        attraction_type = "museum"
                        price = 20.0
                    elif "park" in title_lower or "garden" in title_lower:
                        attraction_type = "park"
                        price = 0.0
                    elif "church" in title_lower or "cathedral" in title_lower:
                        attraction_type = "religious"
                        price = 5.0

                    # Create attraction recommendation
                    attraction = AttractionRecommendation(
                        name=sight.get("title", "Local Attraction"),
                        type=attraction_type,
                        description=sight.get("description", "Popular tourist attraction")[:200],
                        price=price,
                        opening_hours="9 AM - 6 PM",  # Default hours
                        estimated_visit_duration=2.0,  # Default 2 hours
                        popularity_score=float(sight.get("rating", 8.0)),
                        url=sight.get("link"),
                    )
                    attractions.append(attraction)

                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Error parsing attraction: {e}")
                    continue

            # If no top sights, try organic results
            if not attractions:
                organic_results = results.get("organic_results", [])
                for result in organic_results[:5]:
                    try:
                        attraction = AttractionRecommendation(
                            name=result.get("title", "Local Attraction"),
                            type="landmark",
                            description=result.get("snippet", "Popular attraction")[:200],
                            price=10.0,
                            opening_hours="9 AM - 6 PM",
                            estimated_visit_duration=2.0,
                            popularity_score=8.0,
                            url=result.get("link"),
                        )
                        attractions.append(attraction)
                    except (KeyError, ValueError, TypeError) as e:
                        logger.warning(f"Error parsing organic result: {e}")
                        continue

            logger.info(f"Found {len(attractions)} attractions")
            return attractions

        except Exception as e:
            logger.error(f"Error searching attractions: {e}")
            return []
