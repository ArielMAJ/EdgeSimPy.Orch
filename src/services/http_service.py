from typing import Any

import httpx
from fastapi import HTTPException, status
from loguru import logger

from src.utils.dependencies import Owner
from src.utils.vercel_identity import identity_headers


class NotDeliveredException(HTTPException):
    """The other service certainly did nothing with the request."""

    def __init__(self, detail: str):
        super().__init__(status.HTTP_502_BAD_GATEWAY, detail)


class HttpService:
    """Small client for the other EdgeSimPy services."""

    def __init__(
        self,
        name: str,
        url: str,
        api_key: str,
        timeout: float = 15,
        bypass_secret: str = "",
    ):
        self.name = name
        self.url = url
        self.api_key = api_key
        self.timeout = timeout
        self.bypass_secret = bypass_secret

    async def request(
        self,
        method: str,
        path: str,
        owner: Owner | None = None,
        json: Any = None,
        params: dict | None = None,
    ) -> Any:
        headers = {"API-KEY": self.api_key, **identity_headers(self.bypass_secret)}
        if owner is not None:
            headers["X-OWNER-ID"] = str(owner.id)
            headers["X-OWNER-UNLIMITED"] = str(owner.unlimited).lower()
            headers["X-OWNER-EMAIL"] = owner.email
            headers["X-OWNER-NAME"] = owner.name
            headers["X-OWNER-EMAIL-PROVEN"] = str(owner.proven_email).lower()
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(
                    method,
                    f"{self.url}{path}",
                    json=json,
                    headers=headers,
                    params={k: v for k, v in (params or {}).items() if v is not None},
                )
        except (httpx.ConnectError, httpx.ConnectTimeout) as error:
            logger.error(f"{self.name} can't be reached: {error!r}")
            raise NotDeliveredException(f"{self.name} is not available") from error
        except httpx.HTTPError as error:
            logger.error(f"{self.name} did not answer {method} {path}: {error!r}")
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, f"{self.name} is not available"
            ) from error

        if response.status_code == status.HTTP_401_UNAUTHORIZED:
            logger.error(f"{self.name} refused the API key")
            raise NotDeliveredException(f"{self.name} is not configured correctly")
        if response.is_error:
            raise HTTPException(response.status_code, _detail(response))
        if not response.is_success:
            logger.error(f"{self.name} redirected {method} {path}")
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, f"{self.name} is not configured correctly"
            )
        try:
            return response.json() if response.content else None
        except ValueError as error:
            logger.error(f"{self.name} answered {method} {path} with invalid JSON")
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, f"{self.name} gave an invalid answer"
            ) from error


def _detail(response: httpx.Response) -> Any:
    try:
        detail = response.json().get("detail", response.reason_phrase)
    except (ValueError, AttributeError):
        return response.reason_phrase
    if isinstance(detail, list):
        # Without the refused values, which can have links that open files
        return [
            {key: item[key] for key in ("loc", "msg", "type") if key in item}
            for item in detail
            if isinstance(item, dict)
        ]
    return detail
