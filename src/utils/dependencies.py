import secrets
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from src.configs.envs import Config
from src.utils.rate_limits import WRONG_KEYS, address_of


def api_key_dependency(
    request: Request, api_key: str | None = Header(None, alias="API-KEY")
) -> None:
    """Validates the API-KEY header shared between the services."""
    if (
        not api_key
        or not Config.API_KEY
        or not secrets.compare_digest(api_key.encode(), Config.API_KEY.encode())
    ):
        WRONG_KEYS.consume(address_of(request))
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Unauthorized: Invalid or missing API-KEY"
        )


def owner_id_dependency(owner_id: int = Header(alias="X-OWNER-ID")) -> int:
    """Account behind the request, already validated by the BFF."""
    return owner_id


OwnerId = Annotated[int, Depends(owner_id_dependency)]


@dataclass(frozen=True)
class Owner:
    id: int
    unlimited: bool
    """Admins have no limits. The BFF says who they are."""
    email: str = ""
    """As it came in the header, to be sent on in another one."""
    name: str = ""
    """The same"""
    proven_email: bool = False
    """What others shared with an email is only for who showed that it is theirs."""


def owner_dependency(
    owner_id: OwnerId,
    unlimited: bool = Header(False, alias="X-OWNER-UNLIMITED"),
    email: str = Header("", alias="X-OWNER-EMAIL"),
    name: str = Header("", alias="X-OWNER-NAME"),
    proven_email: bool = Header(False, alias="X-OWNER-EMAIL-PROVEN"),
) -> Owner:
    return Owner(owner_id, unlimited, email, name, proven_email)


CurrentOwner = Annotated[Owner, Depends(owner_dependency)]
