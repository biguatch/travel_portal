"""Main chat application for trip planning."""

import asyncio
import os

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from agents.activities_agent import ActivitiesAgent
from agents.attractions_agent import AttractionsAgent
from agents.conversation_agent import ConversationAgent
from agents.flights_agent import FlightsAgent
from agents.hotels_agent import HotelsAgent
from agents.orchestrator_agent import OrchestratorAgent
from models.trip_plan import TripPlan
from services.serpapi_service import SerpAPIService

console = Console()


def display_welcome():
    """Display welcome message."""
    welcome_text = """
# Welcome to AI Trip Planner!

I'm your personal travel assistant. I'll help you plan the perfect trip by asking you a few questions.

I can help you find:
- Hotels and accommodations
- Flight options
- Things to do and activities
- Tourist attractions

Let's start planning your adventure!
"""
    console.print(Panel(Markdown(welcome_text), title="AI Trip Planner", border_style="blue"))


def display_trip_plan(trip_plan: TripPlan):
    """Display the complete trip plan."""
    console.print("\n")
    console.print(
        Panel(
            f"[bold cyan]Complete Trip Plan for {trip_plan.requirements.destination}[/bold cyan]",
            border_style="green",
        )
    )

    # Summary
    console.print("\n[bold yellow]Executive Summary[/bold yellow]")
    console.print(Markdown(trip_plan.summary))

    # Hotels
    console.print("\n[bold yellow]Hotel Recommendations[/bold yellow]")
    if trip_plan.hotels:
        hotel_table = Table(show_header=True, header_style="bold magenta")
        hotel_table.add_column("Hotel", style="cyan")
        hotel_table.add_column("Location", style="green")
        hotel_table.add_column("Price/Night", style="yellow")
        hotel_table.add_column("Rating", style="blue")

        for hotel in trip_plan.hotels[:3]:
            hotel_table.add_row(
                hotel.name, hotel.location, f"${hotel.price_per_night:.2f}", f"{hotel.rating}/5.0"
            )
        console.print(hotel_table)
    else:
        console.print("[dim]Not requested[/dim]")

    # Flights
    console.print("\n[bold yellow]Flight Options[/bold yellow]")
    if trip_plan.outbound_flights:
        flight_table = Table(show_header=True, header_style="bold magenta")
        flight_table.add_column("Direction", style="cyan")
        flight_table.add_column("Airline", style="green")
        flight_table.add_column("Departure", style="yellow")
        flight_table.add_column("Arrival", style="yellow")
        flight_table.add_column("Price", style="blue")
        flight_table.add_column("Stops", style="red")

        for flight in trip_plan.outbound_flights[:2]:
            flight_table.add_row(
                "Outbound",
                flight.airline,
                flight.departure_time.strftime("%Y-%m-%d %H:%M"),
                flight.arrival_time.strftime("%Y-%m-%d %H:%M"),
                f"${flight.price:.2f}",
                str(flight.stops),
            )

        for flight in trip_plan.return_flights[:2]:
            flight_table.add_row(
                "Return",
                flight.airline,
                flight.departure_time.strftime("%Y-%m-%d %H:%M"),
                flight.arrival_time.strftime("%Y-%m-%d %H:%M"),
                f"${flight.price:.2f}",
                str(flight.stops),
            )

        console.print(flight_table)
    else:
        console.print("[dim]Not requested[/dim]")

    # Activities
    if trip_plan.activities:
        console.print("\n[bold yellow]Recommended Activities[/bold yellow]")
        for activity in trip_plan.activities:
            console.print(f"\n[cyan]• {activity.name}[/cyan] - ${activity.price:.2f}")
            console.print(f"  {activity.description}")
            console.print(
                f"  Duration: {activity.duration_hours} hours | Category: {activity.category}"
            )
            if activity.url:
                console.print(f"  [link={activity.url}]🔗 {activity.url}[/link]")

    # Attractions
    if trip_plan.attractions:
        console.print("\n[bold yellow]Must-See Attractions[/bold yellow]")
        for attraction in trip_plan.attractions:
            console.print(f"\n[cyan]• {attraction.name}[/cyan] - ${attraction.price:.2f}")
            console.print(f"  {attraction.description}")
            console.print(f"  Type: {attraction.type} | Hours: {attraction.opening_hours}")
            if attraction.url:
                console.print(f"  [link={attraction.url}]🔗 {attraction.url}[/link]")

    # Budget summary
    console.print("\n[bold yellow]Budget Summary[/bold yellow]")
    console.print(f"Total Budget: ${trip_plan.requirements.budget:.2f}")

    # Calculate component costs
    hotel_cost = (
        min(
            (h.price_per_night * trip_plan.requirements.duration_days for h in trip_plan.hotels),
            default=0,
        )
        if trip_plan.hotels
        else 0
    )

    flight_cost = (
        (
            min((f.price for f in trip_plan.outbound_flights), default=0)
            + min((f.price for f in trip_plan.return_flights), default=0)
        )
        if trip_plan.outbound_flights
        else 0
    )

    activity_cost = sum(a.price for a in trip_plan.activities)
    attraction_cost = sum(a.price for a in trip_plan.attractions)

    # Show breakdown
    console.print("\nCost Breakdown:")
    if trip_plan.requirements.needs_hotels:
        console.print(f"  Hotels: ${hotel_cost:.2f}")
    else:
        console.print("  Hotels: [dim]Not requested[/dim]")

    if trip_plan.requirements.needs_flights:
        console.print(f"  Flights: ${flight_cost:.2f}")
    else:
        console.print("  Flights: [dim]Not requested[/dim]")

    console.print(f"  Activities: ${activity_cost:.2f}")
    console.print(f"  Attractions: ${attraction_cost:.2f}")
    console.print(f"\nEstimated Total Cost: ${trip_plan.total_estimated_cost:.2f}")

    if trip_plan.within_budget:
        console.print("[bold green]✓ Within budget![/bold green]")
    else:
        console.print("[bold red]⚠ Over budget - consider adjusting your selections[/bold red]")


async def main():
    """Main application loop."""
    # Load environment variables
    load_dotenv()

    # Check for API keys
    if not os.getenv("OPENAI_API_KEY"):
        console.print(
            "[bold red]Error: OPENAI_API_KEY environment variable not set![/bold red]\n"
            "Please set your OpenAI API key in the .env file or as an environment variable."
        )
        return

    if not os.getenv("SERPAPI_API_KEY"):
        console.print(
            "[bold red]Error: SERPAPI_API_KEY environment variable not set![/bold red]\n"
            "Please set your SerpAPI key in the .env file.\n"
            "Get your free API key from: https://serpapi.com/"
        )
        return

    display_welcome()

    # Initialize agents and services
    conversation_agent = ConversationAgent()
    orchestrator_agent = OrchestratorAgent()
    api_service = SerpAPIService()

    # Initialize specialized agents
    hotels_agent = HotelsAgent()
    flights_agent = FlightsAgent()
    activities_agent = ActivitiesAgent()
    attractions_agent = AttractionsAgent()

    # Conversation loop
    message_history = None
    requirements = None

    console.print(
        "\n[bold green]Assistant:[/bold green] Hi! I'm excited to help you plan your trip. Where would you like to go?\n"
    )

    while requirements is None:
        user_input = console.input("[bold blue]You:[/bold blue] ").strip()

        if not user_input:
            continue

        if user_input.lower() in ["quit", "exit", "bye"]:
            console.print(
                "\n[bold yellow]Thanks for chatting! Come back when you're ready to plan your trip.[/bold yellow]"
            )
            return

        # Get response from conversation agent
        with console.status("[bold green]Thinking...[/bold green]"):
            requirements, message_history, response = await conversation_agent.gather_requirements(
                user_input, message_history
            )

        console.print(f"\n[bold green]Assistant:[/bold green] {response}\n")

        if requirements:
            # Requirements gathered, create trip plan
            console.print(
                "\n[bold cyan]Great! I have all the information I need. Let me create your personalized trip plan...[/bold cyan]\n"
            )

            with console.status(
                "[bold yellow]Coordinating with specialized agents to build your trip plan...[/bold yellow]"
            ):
                trip_plan = await orchestrator_agent.create_trip_plan(
                    requirements=requirements,
                    api_service=api_service,
                    hotels_agent=hotels_agent,
                    flights_agent=flights_agent,
                    activities_agent=activities_agent,
                    attractions_agent=attractions_agent,
                )

            display_trip_plan(trip_plan)

            # Ask if user wants to modify
            console.print(
                "\n[bold yellow]Would you like to modify anything or plan another trip?[/bold yellow]"
            )
            modify = console.input("[bold blue]You:[/bold blue] ").strip().lower()

            if modify in ["yes", "y", "modify", "change"]:
                requirements = None
                message_history = None
                console.print(
                    "\n[bold green]Assistant:[/bold green] Sure! Let's start over. Where would you like to go?\n"
                )
            else:
                console.print(
                    "\n[bold green]Thanks for using AI Trip Planner! Have a wonderful trip! ✈️[/bold green]"
                )
                break


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n\n[bold yellow]Goodbye! Happy travels! 👋[/bold yellow]")
