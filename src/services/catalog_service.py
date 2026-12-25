"""
The algorithms that come with the system but were adapted from code with its own license.
They are in another repository, which keeps that license apart from the code here.
"""

import asyncio
import re
from typing import Any

import httpx
from fastapi import HTTPException, status
from loguru import logger

from src.configs.envs import Config

ID = re.compile(r"[a-z][a-z0-9_]{0,39}")
MOST_ALGORITHMS = 20
WAITS = (0, 0.5, 1.5)
"""Before each try, as the first run after a release depends on it"""
MAX_BYTES = 400_000
"""Of each file. The Logger refuses smaller ones that are still too large"""


class CatalogService:
    """Reads one commit, which never changes, so it is only read once."""

    _known: list[dict] | None = None

    @classmethod
    async def algorithms(cls) -> list[dict]:
        if cls._known is None and Config.ALGORITHMS_URL:
            async with httpx.AsyncClient(timeout=5) as client:
                catalog = (await cls._read(client, "algorithms.json")).json()
                for item in catalog[:MOST_ALGORITHMS]:
                    # It becomes part of an address
                    if not ID.fullmatch(item["id"]):
                        raise _unavailable(f"{item['id']!r} is not an id")
                codes = await asyncio.gather(
                    *(
                        cls._read(client, f"algorithms/{item['id']}.py")
                        for item in catalog[:MOST_ALGORITHMS]
                    )
                )
            cls._known = [
                {**item, "code": code.text}
                for item, code in zip(catalog, codes, strict=False)
            ]
        return cls._known or []

    @staticmethod
    async def _read(client: httpx.AsyncClient, path: str) -> Any:
        why = ""
        for wait in WAITS:
            await asyncio.sleep(wait)
            try:
                response = await client.get(f"{Config.ALGORITHMS_URL}/{path}")
            except httpx.HTTPError as error:
                why = repr(error)
                continue
            if response.is_success and len(response.content) <= MAX_BYTES:
                return response
            why = f"{path} came with status {response.status_code}"
            if response.status_code < 500 and response.status_code != 429:
                break
        raise _unavailable(why)


def _unavailable(why: str) -> HTTPException:
    logger.error(f"The catalog of algorithms: {why}")
    return HTTPException(status.HTTP_502_BAD_GATEWAY, "The catalog is not available")
