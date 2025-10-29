# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Trip Planner is a multi-agent application built with Pydantic AI. It uses specialized AI agents to coordinate trip planning through natural conversation. The system follows an orchestrator pattern where a main agent delegates to specialized agents for hotels, flights, activities, and attractions.

## Development Commands

### Setup and Installation
```bash
# Install dependencies
uv sync

# Setup environment (copy and edit with your OpenAI API key)
cp .env.example .env
```

### Running the Application
```bash
# Run the main chat application
uv run python main.py

# Run from project root
cd trip_planner && uv run python main.py
```

### Package Management
```bash
# Add a new dependency
uv add package-name

# Add a dev dependency
uv add --dev package-name

# Update dependencies
uv lock --upgrade
```

## Architecture

### Multi-Agent System Design

The application uses a **hierarchical agent delegation pattern**:

1. **ConversationAgent** (`agents/conversation_agent.py`)
   - Entry point for user interaction
   - Returns `TripRequirements | None` as output type
   - Maintains message history across conversation turns
   - Only returns `TripRequirements` when all required info is gathered

2. **OrchestratorAgent** (`agents/orchestrator_agent.py`)
   - Coordinates all specialized agents
   - Uses `OrchestratorDeps` class to inject agent instances and API service
   - Delegates via Pydantic AI's `@agent.tool` decorator
   - Each tool wraps a specialized agent call
   - Synthesizes results into executive summary

3. **Specialized Agents** (Hotels, Flights, Activities, Attractions)
   - Each has `deps_type=MockAPIService` for API access
   - Define tools using `@agent.tool` decorator within `__init__`
   - Tools are closures that capture `ctx: RunContext[MockAPIService]`
   - Return strongly-typed Pydantic model lists

### Key Architecture Patterns

**Agent Tool Pattern:**
```python
# Tools must be defined in __init__ to access self.agent
def __init__(self, model: str = 'openai:gpt-4o'):
    self.agent = Agent[MockAPIService, list[HotelRecommendation]](...)
    
    @self.agent.tool
    async def search_hotels(ctx: RunContext[MockAPIService], ...):
        return await ctx.deps.search_hotels(...)
```

**Orchestrator Delegation:**
```python
# OrchestratorDeps holds all specialized agent instances
class OrchestratorDeps:
    def __init__(self, api_service: MockAPIService):
        self.api_service = api_service
        self.hotels_agent = HotelsAgent()
        # ... other agents

# Tools convert dict -> Pydantic model for type safety
@self.agent.tool
async def get_hotel_recommendations(ctx, requirements_dict: dict):
    requirements = TripRequirements(**requirements_dict)
    return await ctx.deps.hotels_agent.find_hotels(requirements, ctx.deps.api_service)
```

**Message History Management:**
- `result.all_messages()` - Full conversation including system prompts
- `result.new_messages()` - Only new messages from last run
- Pass to `message_history` parameter in next `agent.run()` call

### Data Flow

```
User → ConversationAgent → TripRequirements
         ↓
    OrchestratorAgent (with TripRequirements)
         ↓
    ┌────┴────┬────────┬──────────┐
    ↓         ↓        ↓          ↓
Hotels    Flights  Activities  Attractions
    ↓         ↓        ↓          ↓
    └────┬────┴────────┴──────────┘
         ↓
    TripPlan (compiled with summary)
         ↓
    User (formatted display)
```

### Budget Allocation Strategy

Hardcoded percentages in each agent's `find_*` method:
- Hotels: 40% of total budget (`requirements.budget * 0.4`)
- Flights: 35% of total budget (`requirements.budget * 0.35`)
- Activities: 15% of total budget (`requirements.budget * 0.15`)
- Attractions: 10% (implicit in remaining budget)

## Pydantic Models

All models in `models/` are standard Pydantic `BaseModel` classes:

- **TripRequirements**: Input from conversation agent
  - `duration_days` property calculates trip length
  - `TripType` enum: family, romantic, solo, business, adventure, relaxation

- **Recommendations**: Hotel, Flight, Activity, Attraction models
  - FlightOption has `duration_hours` computed property
  - Models use Field() with descriptions for AI understanding

- **TripPlan**: Aggregates all recommendations
  - `total_estimated_cost` property calculates minimum costs
  - `within_budget` property checks against requirements

## Important Implementation Details

### Async/Await Usage
All agent methods are async:
```python
result = await agent.run(prompt, deps=deps)
recommendations = await specialized_agent.find_*(requirements, api_service)
```

### Model String Format
Pass model names as strings to Agent constructor:
- `'openai:gpt-4o'` (default)
- `'openai:gpt-4o-mini'`
- `'anthropic:claude-3-5-sonnet'`
- `'google-gla:gemini-1.5-flash'`

### Response Text Extraction
To get displayable text from agent results:
```python
result = await agent.run(...)
for msg in result.new_messages():
    if hasattr(msg, 'parts'):
        for part in msg.parts:
            if hasattr(part, 'content') and isinstance(part.content, str):
                response_text = part.content
```

## Extending the System

### Adding a New Specialized Agent

1. Create agent class in `agents/` following the pattern:
   ```python
   class NewAgent:
       def __init__(self, model: str = 'openai:gpt-4o'):
           self.agent = Agent[MockAPIService, OutputType](
               model,
               deps_type=MockAPIService,
               output_type=OutputType,
               system_prompt="..."
           )
           
           @self.agent.tool
           async def tool_name(ctx: RunContext[MockAPIService], ...):
               return await ctx.deps.method(...)
       
       async def find_things(self, requirements, api_service):
           result = await self.agent.run(prompt, deps=api_service)
           return result.output
   ```

2. Add to `OrchestratorDeps.__init__`:
   ```python
   self.new_agent = NewAgent()
   ```

3. Add tool in `OrchestratorAgent.__init__`:
   ```python
   @self.agent.tool
   async def get_new_recommendations(ctx, requirements_dict):
       requirements = TripRequirements(**requirements_dict)
       return await ctx.deps.new_agent.find_things(requirements, ctx.deps.api_service)
   ```

4. Update `create_trip_plan` to call agent and add to TripPlan model

### Replacing MockAPIService

The `MockAPIService` is intentionally structured to be replaced:
- Each method signature matches what agents expect
- Return types are already the Pydantic models
- Async methods ready for real API calls
- Simply swap implementation with real API clients (httpx recommended)

## Environment Configuration

Required:
- `OPENAI_API_KEY` - Must be set in `.env` or environment

Optional:
- `MODEL_NAME` - Override default model for all agents

The application loads environment variables via `python-dotenv` in `main.py:main()`.
