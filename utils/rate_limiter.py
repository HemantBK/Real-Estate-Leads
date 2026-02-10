import asyncio
import time
from typing import Dict


class RateLimiter:
    """Simple async rate limiter per source."""

    _instances: Dict[str, "RateLimiter"] = {}

    def __init__(self, source: str, min_interval: float = 3.0):
        self.source = source
        self.min_interval = min_interval
        self._last_request: float = 0

    @classmethod
    def get(cls, source: str, min_interval: float = 3.0) -> "RateLimiter":
        if source not in cls._instances:
            cls._instances[source] = cls(source, min_interval)
        return cls._instances[source]

    async def wait(self):
        """Wait until enough time has passed since last request."""
        elapsed = time.time() - self._last_request
        if elapsed < self.min_interval:
            await asyncio.sleep(self.min_interval - elapsed)
        self._last_request = time.time()
