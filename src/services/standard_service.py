import asyncio
import time
from collections.abc import Awaitable, Callable

from fastapi import HTTPException
from loguru import logger

from src.services.catalog_service import CatalogService
from src.services.clients import logger_client, simulator_client

NEWS_EVERY_SECONDS = 5 * 60
TRY_AGAIN_SECONDS = 30


class StandardService:
    """
    The algorithms that come with the system. The simulator has the code of some, and a
    catalog has the others. The Logger keeps them all like the ones of people, so that
    admins can change them.
    """

    _next_time = 0.0
    _asking = asyncio.Lock()

    @classmethod
    async def bring_news(cls) -> None:
        """Without one of them, what the Logger already has still works."""
        async with cls._asking:
            if time.monotonic() < cls._next_time:
                return
            wait = NEWS_EVERY_SECONDS
            # In the order that people see them
            for read in (cls._of_simulator, CatalogService.algorithms):
                if not await cls._bring(read):
                    wait = TRY_AGAIN_SECONDS
                    break
            cls._next_time = time.monotonic() + wait

    @staticmethod
    async def _of_simulator() -> list[dict]:
        return await simulator_client().request("GET", "/simulation/algorithms")

    @staticmethod
    async def _bring(read: Callable[[], Awaitable[list[dict]]]) -> bool:
        try:
            if algorithms := await read():
                await logger_client().request(
                    "PUT", "/algorithms/standard", json=algorithms
                )
            return True
        except HTTPException as error:
            logger.error(f"No news of the standard algorithms: {error.detail}")
            return False
