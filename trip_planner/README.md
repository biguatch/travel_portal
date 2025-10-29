# AI Trip Planner

A multi-agent Python application built with Pydantic AI that helps users plan trips through natural conversation.

## Features

- **Conversational Interface**: Natural chat-based interaction to gather trip requirements
- **Multi-Agent Architecture**: Specialized agents for different aspects of trip planning
  - Conversation Agent: Gathers trip requirements
  - Hotels Agent: Finds accommodation options
  - Flights Agent: Searches for flight options
  - Activities Agent: Recommends things to do
  - Attractions Agent: Suggests tourist attractions
  - Orchestrator Agent: Coordinates all agents and creates comprehensive trip plans

- **Intelligent Planning**: Considers budget, trip type, preferences, and traveler count
- **Beautiful Output**: Rich terminal interface with tables and formatted displays

## Architecture

The application uses a service-based architecture with clear separation of concerns:

```
trip_planner/
├── agents/                    # AI agents for different tasks
│   ├── conversation_agent.py # Gathers requirements
│   ├── hotels_agent.py       # Hotel recommendations
│   ├── flights_agent.py      # Flight options
│   ├── activities_agent.py   # Activity suggestions
│   ├── attractions_agent.py  # Tourist attractions
│   └── orchestrator_agent.py # Coordinates all agents
├── models/                    # Pydantic data models
│   ├── trip_requirements.py  # Trip requirements model
│   ├── recommendations.py    # Recommendation models
│   └── trip_plan.py          # Complete trip plan model
├── services/                  # External services
│   ├── serpapi_config.py     # SerpAPI configuration
│   └── serpapi_service.py    # SerpAPI integration for real-time search
└── main.py                    # Main chat application
```

## How It Works

### Multi-Agent Workflow

1. **Conversation Agent** engages with the user to gather all necessary trip information through natural conversation
2. **Orchestrator Agent** receives the complete requirements and delegates tasks to specialized agents:
   - **Hotels Agent** - Uses tools to search for accommodations matching budget and trip type
   - **Flights Agent** - Finds flight options for outbound and return journeys
   - **Activities Agent** - Recommends experiences based on trip type (family, romantic, adventure, etc.)
   - **Attractions Agent** - Suggests must-see landmarks and tourist attractions
3. **Orchestrator Agent** compiles all recommendations into a comprehensive trip plan with an executive summary

### Key Features

- **Agent Delegation**: The orchestrator delegates to specialized agents using Pydantic AI's tool system
- **Type Safety**: All data is validated using Pydantic models
- **Message History**: Maintains conversation context across multiple interactions
- **Budget Awareness**: Automatically allocates budget across different categories (40% hotels, 35% flights, 15% activities)

## Installation

1. Ensure you have Python 3.10+ installed

2. Install `uv` package manager (if not already installed):
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

3. Navigate to the project directory:
```bash
cd trip_planner
```

4. Install dependencies:
```bash
uv sync
```

5. Set up environment variables:
```bash
cp .env.example .env
```

6. Edit `.env` and add your API keys:
```
OPENAI_API_KEY=your_actual_openai_key_here
SERPAPI_API_KEY=your_actual_serpapi_key_here
```

Get your OpenAI API key from: https://platform.openai.com/api-keys
Get your SerpAPI key from: https://serpapi.com/

## Usage

Run the application:
```bash
uv run python main.py
```

The application will start a conversational interface where you'll be asked about your trip.

### Trip Types

Choose from these trip types for personalized recommendations:
- **family** - Family-friendly activities and accommodations
- **romantic** - Romantic experiences and upscale options
- **solo** - Independent traveler recommendations
- **business** - Business-friendly hotels and efficient scheduling
- **adventure** - Outdoor activities and adventurous experiences
- **relaxation** - Spa, beaches, and relaxing activities

## Example Session

```
╭─ AI Trip Planner ─────────────────────────────────────╮
│ Welcome to AI Trip Planner!                           │
│                                                       │
│ I'm your personal travel assistant. I'll help you    │
│ plan the perfect trip by asking you a few questions. │
╰───────────────────────────────────────────────────────╯