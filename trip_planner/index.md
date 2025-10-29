# AI Trip Planner - Project Index

## Overview

A multi-agent trip planning application using Pydantic AI. The application uses specialized AI agents to help users plan complete trips through natural conversation.

## Project Structure

### Agents (`agents/`)

Each agent is responsible for a specific aspect of trip planning:

| File | Class | Purpose |
|------|-------|---------|
| `conversation_agent.py` | `ConversationAgent` | Gathers trip requirements through natural conversation |
| `hotels_agent.py` | `HotelsAgent` | Finds and recommends hotels based on requirements |
| `flights_agent.py` | `FlightsAgent` | Searches for flight options (outbound and return) |
| `activities_agent.py` | `ActivitiesAgent` | Recommends activities and experiences |
| `attractions_agent.py` | `AttractionsAgent` | Suggests tourist attractions and landmarks |
| `orchestrator_agent.py` | `OrchestratorAgent` | Coordinates all agents and creates trip plan |

### Models (`models/`)

Pydantic models for type-safe data validation:

| File | Classes | Purpose |
|------|---------|---------|
| `trip_requirements.py` | `TripRequirements`, `TripType` | User's trip requirements and preferences |
| `recommendations.py` | `ActivityRecommendation`, `HotelRecommendation`, `FlightOption`, `AttractionRecommendation` | Individual recommendation models |
| `trip_plan.py` | `TripPlan` | Complete trip plan with all recommendations |

### Services (`services/`)

External service integrations:

| File | Class | Purpose |
|------|-------|---------|
| `mock_api_service.py` | `MockAPIService` | Mock API service for demonstration (replace with real APIs) |

### Main Application

| File | Purpose |
|------|---------|
| `main.py` | Main chat application with Rich terminal interface |

## Key Design Patterns

### 1. Agent Delegation

The `OrchestratorAgent` delegates tasks to specialized agents using Pydantic AI's tool system:

```python
@agent.tool
async def get_hotel_recommendations(ctx, requirements_dict):
    requirements = TripRequirements(**requirements_dict)
    return await ctx.deps.hotels_agent.find_hotels(requirements, ctx.deps.api_service)
```

### 2. Dependency Injection

Agents use Pydantic AI's dependency system to access shared services:

```python
Agent[MockAPIService, list[HotelRecommendation]](
    model,
    deps_type=MockAPIService,
    ...
)
```

### 3. Type Safety

All data structures are validated using Pydantic models:

```python
class TripRequirements(BaseModel):
    destination: str
    start_date: date
    end_date: date
    trip_type: TripType
    budget: float
    ...
```

### 4. Message History Management

Maintains conversational context across multiple turns:

```python
result = await agent.run(
    user_message,
    message_history=message_history
)
```

## Agent Communication Flow

```
User Input
    ↓
ConversationAgent (gathers requirements)
    ↓
OrchestratorAgent (coordinates planning)
    ↓
├── HotelsAgent (finds hotels)
├── FlightsAgent (finds flights)
├── ActivitiesAgent (finds activities)
└── AttractionsAgent (finds attractions)
    ↓
TripPlan (compiled results)
    ↓
User Output (formatted display)
```

## Configuration

- **Environment Variables**: `.env` file
  - `OPENAI_API_KEY`: Required for AI models
  - `MODEL_NAME`: Optional, defaults to `openai:gpt-4o`

- **Budget Allocation**:
  - Hotels: 40% of total budget
  - Flights: 35% of total budget
  - Activities: 15% of total budget
  - Attractions: 10% of total budget

## Extension Points

### Adding New Agents

1. Create new agent class in `agents/` directory
2. Define tools using `@agent.tool` decorator
3. Add agent to `OrchestratorAgent` dependencies
4. Create tool in orchestrator to call new agent

### Adding Real API Integrations

Replace `MockAPIService` methods with real API calls:
- Hotels: Booking.com, Expedia API
- Flights: Skyscanner, Amadeus API
- Activities: Viator, GetYourGuide API
- Attractions: Google Places API

### Customizing Models

Different AI models can be used for different agents:
- Fast/cheap model for conversation: `openai:gpt-4o-mini`
- Powerful model for orchestration: `openai:gpt-4o`
- Alternative providers: `anthropic:claude-3-5-sonnet`, `google-gla:gemini-1.5-flash`

## Testing

To add tests:

```bash
uv add --dev pytest pytest-asyncio
```

Create tests for:
- Model validation
- Agent responses
- Message history management
- Budget calculations

## Future Enhancements

- [ ] Add database persistence for trip plans
- [ ] Implement user authentication
- [ ] Add web interface (FastAPI + React)
- [ ] Support multiple destinations (multi-city trips)
- [ ] Add calendar integration
- [ ] Implement price tracking and alerts
- [ ] Add collaborative planning (multiple users)
- [ ] Support different currencies
- [ ] Add travel insurance recommendations
- [ ] Integrate with actual booking systems
