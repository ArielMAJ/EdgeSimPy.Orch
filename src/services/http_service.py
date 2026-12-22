from typing import Any

import httpx
from fastapi import HTTPException, status
from loguru import logger


class HttpService:
    """Small client for the other EdgeSimPy services."""

    def __init__(self, name: str, url: str, api_key: str, timeout: float = 15):
        self.name = name
        self.url = url
        self.api_key = api_key
        self.timeout = timeout

    async def request(
        self,
        method: str,
        path: str,
        owner_id: int | None = None,
        json: Any = None,
        params: dict | None = None,
    ) -> Any:
        headers = {"API-KEY": self.api_key}
        if owner_id is not None:
            headers["X-OWNER-ID"] = str(owner_id)
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(
                    method,
                    f"{self.url}{path}",
                    json=json,
                    headers=headers,
                    params={k: v for k, v in (params or {}).items() if v is not None},
                )
        except httpx.HTTPError as error:
            logger.error(f"{self.name} did not answer {method} {path}: {error!r}")
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, f"{self.name} is not available"
            ) from error

        if response.status_code == status.HTTP_401_UNAUTHORIZED:
            logger.error(f"{self.name} refused the API key")
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, f"{self.name} is not configured correctly"
            )
        if response.is_error:
            raise HTTPException(response.status_code, _detail(response))
        return response.json() if response.content else None


def _detail(response: httpx.Response) -> Any:
    try:
        return response.json().get("detail", response.reason_phrase)
    except (ValueError, AttributeError):
        return response.reason_phrase
