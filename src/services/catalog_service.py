"""
The algorithms that come with the system. Each catalog is a repository of its own, so that
the license of one stays apart from the others, and from the code here.
"""

import asyncio
import re
from typing import Any

import httpx
from fastapi import HTTPException, status
from loguru import logger

ID = re.compile(r"[a-z][a-z0-9_]{0,39}")
MOST_ALGORITHMS = 20
WAITS = (0, 0.5, 1.5)
"""Before each try, as the first run after a release depends on it"""
MAX_BYTES = 400_000
"""Of each file. The Logger refuses smaller ones that are still too large"""
WITHOUT = {"license": None, "source_url": None, "is_instant": False}
"""What a catalog means when it doesn't say it"""


class CatalogService:
    """Reads one commit, which never changes, so each catalog is only read once."""

    _known: dict[str, list[dict]] = {}

    @classmethod
    async def algorithms(cls, url: str) -> list[dict]:
        if url not in cls._known:
            cls._known[url] = await cls._all(url)
        return cls._known[url]

    @classmethod
    async def _all(cls, url: str) -> list[dict]:
        async with httpx.AsyncClient(timeout=5) as client:
            catalog = cls._items(await cls._read(client, f"{url}/algorithms.json"))
            codes = await asyncio.gather(
                *(
                    cls._read(client, f"{url}/algorithms/{item['id']}.py")
                    for item in catalog
                )
            )
        return [
            {**WITHOUT, **item, "code": code.text}
            for item, code in zip(catalog, codes, strict=True)
        ]

    @staticmethod
    def _items(response: httpx.Response) -> list[dict]:
        try:
            catalog = response.json()[:MOST_ALGORITHMS]
            for item in catalog:
                # It becomes part of an address
                if not ID.fullmatch(item["id"]):
                    raise _unavailable(f"{item['id']!r} is not an id")
        except (ValueError, TypeError, LookupError) as error:
            raise _unavailable(f"algorithms.json is not a list: {error!r}") from error
        return catalog

    @staticmethod
    async def _read(client: httpx.AsyncClient, address: str) -> Any:
        why = ""
        for wait in WAITS:
            await asyncio.sleep(wait)
            try:
                response = await client.get(address)
            except httpx.HTTPError as error:
                why = f"{address}: {error!r}"
                continue
            if response.is_success and len(response.content) <= MAX_BYTES:
                return response
            why = f"{address} came with status {response.status_code}"
            if response.status_code < 500 and response.status_code != 429:
                break
        raise _unavailable(why)


def _unavailable(why: str) -> HTTPException:
    logger.error(f"The catalog of algorithms: {why}")
    return HTTPException(status.HTTP_502_BAD_GATEWAY, "The catalog is not available")
