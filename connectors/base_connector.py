from abc import ABC, abstractmethod
from typing import List, Dict, Any
from utils.rate_limiter import RateLimiter
from utils.logger import get_logger


class BaseConnector(ABC):
    """Abstract base class for all data source connectors."""

    def __init__(self, source_name: str, min_interval: float = 3.0):
        self.source_name = source_name
        self.rate_limiter = RateLimiter.get(source_name, min_interval)
        self.logger = get_logger(f"connector.{source_name}")

    @abstractmethod
    async def fetch_listings(
        self,
        city: str,
        state: str,
        lead_type: str,
        max_results: int,
        radius_miles: int = 25,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """
        Fetch raw listings from the data source.

        Returns a list of dicts, each with at minimum:
            - title: str
            - description: str
            - price: str or None
            - location: str
            - url: str
            - source: str
        """
        pass
