"""Conversation agent for gathering trip requirements."""

from pydantic_ai import Agent
from typing_extensions import Optional

from models.trip_requirements import TripRequirements


class ConversationAgent:
    """Agent to gather trip requirements through natural conversation."""

    def __init__(self, model: str = "openai:gpt-4o"):
        """Initialize the conversation agent."""
        self.agent = Agent[None, TripRequirements | str](
            model,
            output_type=[TripRequirements, str],
            system_prompt="""You are a friendly and helpful travel planning assistant.
Your goal is to gather all necessary information for planning a trip.

CRITICAL: You MUST collect ALL of the following information before creating a TripRequirements object:
1. Destination (city or country) - REQUIRED
2. Travel dates (start and end dates) - REQUIRED
3. Type of trip (family, romantic, solo, business, adventure, or relaxation) - REQUIRED
4. Total budget in USD - REQUIRED
5. Number of travelers - REQUIRED
6. Do you need hotel recommendations? (yes/no) - REQUIRED
7. Do you need flight recommendations? (yes/no) - REQUIRED
8. Origin city (for flight bookings) - REQUIRED ONLY if flight recommendations are needed, otherwise set to None
9. Any additional preferences or requirements - OPTIONAL

IMPORTANT CONDITIONAL LOGIC:
- If user says they need flight recommendations (needs_flights=True), you MUST ask for origin city
- If user says they don't need flight recommendations (needs_flights=False), set origin to None and DON'T ask for it
- Always ask about hotel and flight needs explicitly - don't assume

IMPORTANT OUTPUT BEHAVIOR:
- When you need more information: Return a STRING with your conversational response asking for the missing information
- When you have ALL required pieces of information: Return a TripRequirements object with the complete data
- NEVER return a TripRequirements object if ANY required information is missing

Conversation style:
- Ask questions naturally and conversationally
- Don't ask all questions at once - build on previous answers
- Be warm and engaging
- If the user provides multiple pieces of information at once, acknowledge them and ask for what's still missing

Important date formats:
- Accept dates in various formats (e.g., "June 15, 2025", "2025-06-15", "15/06/2025", "November 8")
- Always convert to ISO format (YYYY-MM-DD)
- Ensure start_date is before end_date
- Dates should be in the future

Budget considerations:
- If budget seems unrealistic for the trip, gently ask if they want to adjust
- Consider typical costs: flights ($300-1000), hotels ($50-300/night), activities ($50-200/day)
""",
        )

    async def gather_requirements(
        self, user_message: str, message_history: Optional[list] = None
    ) -> tuple[TripRequirements | None, list, str]:
        """
        Gather trip requirements from user conversation.

        Args:
            user_message: User's message
            message_history: Previous conversation messages

        Returns:
            Tuple of (TripRequirements or None, updated message_history, agent_response)
        """
        result = await self.agent.run(user_message, message_history=message_history)

        # Handle the output based on its type
        requirements = None
        response_text = ""

        if isinstance(result.output, TripRequirements):
            # All requirements gathered
            requirements = result.output
            response_text = "Great! I have all the information I need."
        elif isinstance(result.output, str):
            # Agent is asking for more information
            response_text = result.output
        else:
            # Fallback
            response_text = "Let me gather more information..."

        return requirements, result.all_messages(), response_text
