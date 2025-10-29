# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Trip Planner is a multi-agent application built with Pydantic AI. It uses specialized AI agents to coordinate trip planning through natural conversation. The system follows an orchestrator pattern where a main agent delegates to specialized agents for hotels, flights, activities, and attractions.

## Development Commands

### Setup and Installation
```bash
# Install dependencies
uv sync

# Setup environment (copy and edit with your API keys)
cp .env.example .env
# Edit .env and add:
# - OPENAI_API_KEY (required)
# - SERPAPI_API_KEY (required - get from https://serpapi.com/)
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
   - Each has `deps_type=SerpAPIService` for real-time search API access
   - Define tools using `@agent.tool` decorator within `__init__`
   - Tools are closures that capture `ctx: RunContext[SerpAPIService]`
   - Return strongly-typed Pydantic model lists

### Key Architecture Patterns

**Agent Tool Pattern:**
```python
# Tools must be defined in __init__ to access self.agent
def __init__(self, model: str = 'openai:gpt-4o'):
    self.agent = Agent[SerpAPIService, list[HotelRecommendation]](...)
    
    @self.agent.tool
    async def search_hotels(ctx: RunContext[SerpAPIService], ...):
        return await ctx.deps.search_hotels(...)
```

**Orchestrator Delegation:**
```python
# OrchestratorDeps holds all specialized agent instances
class OrchestratorDeps:
    def __init__(self, api_service: SerpAPIService):
        self.api_service = api_service
        self.hotels_agent = HotelsAgent()
        # ... other agents

# Agents are called directly, not via tools (to avoid serialization issues)
async def create_trip_plan(self, requirements, api_service):
    deps = OrchestratorDeps(api_service)
    hotels = await deps.hotels_agent.find_hotels(requirements, api_service)
    flights_dict = await deps.flights_agent.find_flights(requirements, api_service)
    # ... etc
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
  - ActivityRecommendation and AttractionRecommendation include optional `url` field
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
           self.agent = Agent[SerpAPIService, OutputType](
               model,
               deps_type=SerpAPIService,
               output_type=OutputType,
               system_prompt="..."
           )
           
           @self.agent.tool
           async def tool_name(ctx: RunContext[SerpAPIService], ...):
               return await ctx.deps.method(...)
       
       async def find_things(self, requirements, api_service):
           result = await self.agent.run(prompt, deps=api_service)
           return result.output
   ```

2. Add to `OrchestratorDeps.__init__`:
   ```python
   self.new_agent = NewAgent()
   ```

3. Update `create_trip_plan` to call agent directly:
   ```python
   async def create_trip_plan(self, requirements, api_service):
       deps = OrchestratorDeps(api_service)
       new_things = await deps.new_agent.find_things(requirements, api_service)
       # Add to TripPlan construction
   ```

4. Add new field to TripPlan model and update display in `main.py`

### SerpAPI Service Implementation

The `SerpAPIService` provides real-time search capabilities:
- **Hotels**: Google Hotels API - returns real hotel listings with prices, ratings, amenities
- **Flights**: Google Flights API - returns actual flight options with times, prices, stops
- **Activities**: Google Web Search - returns activities and things to do with smart price estimation based on keywords
- **Attractions**: Google Search/Top Sights - returns tourist attractions with official URLs

Each method:
- Makes async calls to SerpAPI
- Parses JSON responses into Pydantic models
- Implements budget filtering
- Handles errors gracefully with logging
- Returns empty lists on failures

**Configuration** (`services/serpapi_config.py`):
- Loads `SERPAPI_API_KEY` from environment
- Provides default settings (currency, language, timeouts)
- Validates required API key is present

**Rate Limits**:
- Free tier: 100 searches/month
- Each trip plan uses ~4-5 API calls (hotels, flights, activities, attractions)
- Plan for ~20-25 trips per month on free tier

## Environment Configuration

Required:
- `OPENAI_API_KEY` - OpenAI API key for LLM calls (get from https://platform.openai.com/api-keys)
- `SERPAPI_API_KEY` - SerpAPI key for real-time search (get from https://serpapi.com/)

Optional:
- `MODEL_NAME` - Override default model for all agents
- `SERPAPI_CURRENCY` - Default currency for prices (default: USD)
- `SERPAPI_LANGUAGE` - Default language for searches (default: en)
- `SERPAPI_TIMEOUT` - API timeout in seconds (default: 30)
- `SERPAPI_MAX_RESULTS` - Max results per search (default: 10)

The application loads environment variables via `python-dotenv` in `main.py:main()`.

## Additional Documentation

- **`SERPAPI_IMPLEMENTATION.md`** - Comprehensive guide to SerpAPI integration, setup, and troubleshooting
- **`README.md`** - Project overview and quick start guide
- **`index.md`** - Complete project structure and file index
