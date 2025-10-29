# Web Search Integration for Trip Planner

## Overview

The trip planner agents now have web search capability to find real, verified information about attractions, hotels, activities, and flights.

## Architecture

### Components

1. **SearchService** (`services/search_service.py`)
   - Provides web search functionality to agents
   - Framework for integrating with search APIs
   - Currently returns guidance for agents to use their training data

2. **AttractionsAgent** (`agents/attractions_agent.py`)
   - Enhanced with `web_search` tool
   - Can search for attraction websites, hours, and prices
   - Uses GPT-4's extensive training data for major attractions

### How It Works

```
User Request → Agent → web_search tool → SearchService → Results → Agent → Response
```

## Current Implementation

### Development Mode

In the current development setup:
- `SearchService.search()` provides a framework for web search
- Agents receive guidance to use their training data (GPT-4 knowledge)
- GPT-4 knows real URLs for major worldwide attractions

### Why This Approach?

**GPT-4 Training Data Includes:**
- Official websites for major museums, landmarks, parks
- Current/recent operating hours and ticket prices
- Accurate descriptions and historical information

**Examples of Known URLs:**
- Louvre Museum: https://www.louvre.fr
- British Museum: https://www.britishmuseum.org
- Eiffel Tower: https://www.toureiffel.paris
- Met Museum: https://www.metmuseum.org

## Production Integration

To integrate with a real search API:

###  1. Choose a Search Provider

Options:
- **Google Custom Search API** (recommended)
  - Comprehensive results
  - $5 per 1000 queries after free tier
  
- **Bing Search API**
  - Good results
  - Part of Azure Cognitive Services
  
- **Brave Search API**
  - Privacy-focused
  - Independent index

- **DuckDuckGo API**
  - Free
  - Privacy-focused
  - Limited commercial use

### 2. Update SearchService

```python
# services/search_service.py

import httpx

class SearchService:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://www.googleapis.com/customsearch/v1"
    
    async def search(self, query: str, num_results: int = 5) -> str:
        """Perform real web search using Google Custom Search API."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.base_url,
                params={
                    "key": self.api_key,
                    "cx": "your_search_engine_id",
                    "q": query,
                    "num": num_results
                }
            )
            data = response.json()
            
            # Format results for agent
            results = []
            for item in data.get("items", []):
                results.append(f"""
Title: {item['title']}
URL: {item['link']}
Snippet: {item['snippet']}
""")
            
            return "\n---\n".join(results)
```

### 3. Update Environment Variables

```bash
# .env
GOOGLE_SEARCH_API_KEY=your_api_key_here
GOOGLE_SEARCH_ENGINE_ID=your_search_engine_id_here
```

### 4. Initialize with API Key

```python
# agents/attractions_agent.py

def __init__(self, model: str = "openai:gpt-4o", search_api_key: str = None):
    self.search_service = SearchService(api_key=search_api_key)
    # ... rest of initialization
```

## Agent Usage

Agents can use the `web_search` tool:

```python
# Inside agent execution
result = await web_search("Jerónimos Monastery Lisbon official website")
# Returns formatted search results with URLs
```

### Example Agent Workflow

1. Agent receives request for Lisbon attractions
2. Uses `search_attractions` tool to get destination info
3. Identifies real attractions (Jerónimos Monastery, Belém Tower, etc.)
4. For each attraction:
   - Calls `web_search("Jerónimos Monastery official website")`
   - Extracts URL from results
   - Calls `web_search("Jerónimos Monastery hours prices")`
   - Extracts current information
5. Returns list of attractions with verified URLs and info

## Testing

### Test with Development Mode

```python
from services.search_service import SearchService

async def test_search():
    service = SearchService()
    result = await service.search("Louvre Museum Paris official website")
    print(result)

# Run: asyncio.run(test_search())
```

### Test with Real API

```python
async def test_real_search():
    service = SearchService(api_key="your_key")
    result = await service.search("Eiffel Tower opening hours 2025")
    print(result)
```

## Benefits

### Real-Time Information
- Current hours and prices
- Recent changes or closures
- New attractions

### Verification
- Official websites confirmed
- Accurate contact information
- Reliable descriptions

### Coverage
- Lesser-known attractions
- Local gems
- New destinations

## Limitations

### Development Mode
- Relies on GPT-4 training data (cutoff: early 2024)
- No real-time updates
- Limited to well-known attractions

### Production Mode (with API)
- API costs per query
- Rate limits
- Requires API key management

## Best Practices

1. **Cache Results**: Store search results to avoid repeated queries
2. **Verify URLs**: Check that URLs are from official sources
3. **Handle Errors**: Gracefully fall back if search fails
4. **Rate Limiting**: Respect API rate limits
5. **User Privacy**: Don't log sensitive search queries

## Future Enhancements

1. **Intelligent Caching**
   - Store attraction URLs in database
   - Refresh periodically
   - Reduce API calls

2. **Multiple Search Providers**
   - Fallback to different APIs
   - Cross-reference results
   - Higher reliability

3. **Specialized Searches**
   - Hotel booking APIs (Booking.com, Expedia)
   - Flight APIs (Skyscanner, Amadeus)
   - Activity APIs (GetYourGuide, Viator)

4. **Result Ranking**
   - Prefer official sites (.gov, .org)
   - Rank by relevance
   - Filter spam/ads

## Summary

The web search integration provides a framework for agents to find real, verified information. In development mode, it leverages GPT-4's extensive knowledge. In production, it can integrate with any search API for real-time, current information.

**Key Point**: Even without a real search API, GPT-4 has been trained on millions of websites and knows the official URLs and information for major attractions worldwide. The system instructs agents to use this knowledge responsibly.
