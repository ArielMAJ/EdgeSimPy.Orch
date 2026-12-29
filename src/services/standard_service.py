import asyncio
import time

from fastapi import HTTPException
from loguru import logger

from src.configs.envs import Config
from src.services.catalog_service import CatalogService
from src.services.clients import logger_client

NEWS_EVERY_SECONDS = 5 * 60
TRY_AGAIN_SECONDS = 10


class StandardService:
    """
    The algorithms that come with the system, from the catalogs with their code. The
    Logger keeps them all like the ones of people, so that admins can change them.
    """

    _next_time = 0.0
    _asking = asyncio.Lock()

    @classmethod
    async def bring_news(cls) -> None:
        """Without one of them, the others and what the Logger already has still work."""
        async with cls._asking:
            if time.monotonic() < cls._next_time:
                return
            wait = NEWS_EVERY_SECONDS
            # In the order that people see them
            for url in filter(None, Config.CATALOGS):
                if not await cls._bring(url):
                    wait = TRY_AGAIN_SECONDS
            cls._next_time = time.monotonic() + wait

    @staticmethod
    async def _bring(url: str) -> bool:
        try:
            if algorithms := await CatalogService.algorithms(url):
                await logger_client().request(
                    "PUT", "/algorithms/standard", json=algorithms
                )
            return True
        except HTTPException as error:
            logger.error(f"No news of the algorithms of {url}: {error.detail}")
            return False
