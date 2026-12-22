import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from src.configs.envs import Config


def api_key_dependency(api_key: str | None = Header(None, alias="API-KEY")) -> None:
    """Validates the API-KEY header shared between the services."""
    if (
        not api_key
        or not Config.API_KEY
        or not secrets.compare_digest(api_key.encode(), Config.API_KEY.encode())
    ):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Unauthorized: Invalid or missing API-KEY"
        )


def owner_id_dependency(owner_id: int = Header(alias="X-OWNER-ID")) -> int:
    """Account behind the request, already validated by the BFF."""
    return owner_id


OwnerId = Annotated[int, Depends(owner_id_dependency)]
