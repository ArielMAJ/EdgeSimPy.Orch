from typing import Any

from fastapi import APIRouter

from src.services.clients import logger_client
from src.utils.dependencies import CurrentOwner

router = APIRouter()


@router.get("")
async def get_accounts() -> Any:
    """Whether there is room for one more account."""
    return await logger_client().request("GET", "/accounts")


@router.post("/me", status_code=204)
async def enter(owner: CurrentOwner) -> None:
    """Gives the account a place in the system, if there is room."""
    await logger_client().request("POST", "/accounts/me", owner)


@router.get("/me/usage")
async def get_usage(owner: CurrentOwner) -> Any:
    """How much the account uses, and how much it can."""
    return await logger_client().request("GET", "/usage", owner)
