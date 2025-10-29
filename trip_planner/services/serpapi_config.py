"""Configuration for SerpAPI service."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class SerpAPIConfig:
    """Configuration class for SerpAPI settings."""

    api_key: str
    default_currency: str = "USD"
    default_language: str = "en"
    timeout: int = 30
    max_results_per_search: int = 10

    @classmethod
    def from_env(cls) -> "SerpAPIConfig":
        """
        Create configuration from environment variables.

        Returns:
            SerpAPIConfig instance

        Raises:
            ValueError: If SERPAPI_API_KEY is not set
        """
        api_key = os.getenv("SERPAPI_API_KEY")
        if not api_key:
            raise ValueError(
                "SERPAPI_API_KEY environment variable is required. "
                "Please set it in your .env file. "
                "Get your API key from: https://serpapi.com/"
            )

        return cls(
            api_key=api_key,
            default_currency=os.getenv("SERPAPI_CURRENCY", "USD"),
            default_language=os.getenv("SERPAPI_LANGUAGE", "en"),
            timeout=int(os.getenv("SERPAPI_TIMEOUT", "30")),
            max_results_per_search=int(os.getenv("SERPAPI_MAX_RESULTS", "10")),
        )

    def get_base_params(self) -> dict:
        """
        Get base parameters for SerpAPI requests.

        Returns:
            Dictionary of base parameters
        """
        return {"api_key": self.api_key, "hl": self.default_language}
