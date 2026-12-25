import asyncio
import time

from fastapi import HTTPException
from loguru import logger

from src.services.clients import logger_client, simulator_client

NEWS_EVERY_SECONDS = 5 * 60


class StandardService:
    """
    The algorithms that come with the system. The simulator has their code, and the
    Logger keeps them like the ones of people, so that admins can change them.
    """

    _next_time = 0.0
    _asking = asyncio.Lock()

    @classmethod
    async def bring_news(cls) -> None:
        """Without the simulator, the ones that the Logger already has still work."""
        async with cls._asking:
            if time.monotonic() < cls._next_time:
                return
            try:
                algorithms = await simulator_client().request(
                    "GET", "/simulation/algorithms"
                )
                await logger_client().request(
                    "PUT", "/algorithms/standard", json=algorithms
                )
            except HTTPException as error:
                logger.error(f"No news of the standard algorithms: {error.detail}")
                return
            cls._next_time = time.monotonic() + NEWS_EVERY_SECONDS
