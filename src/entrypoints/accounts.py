import asyncio
from typing import Annotated, Any

from fastapi import APIRouter, Header, Path

from src.services.clients import credits_client, logger_client
from src.utils.dependencies import CurrentOwner, Owner

router = APIRouter()


@router.get("")
async def get_accounts(email: str = Header("", alias="X-OWNER-EMAIL")) -> Any:
    """Whether there is room for one more account, or for the person with this email."""
    person = Owner(id=0, unlimited=False, email=email)
    return await logger_client().request("GET", "/accounts", person)


@router.post("/me", status_code=204)
async def enter(owner: CurrentOwner) -> None:
    """Gives the account a place in the system, if there is room."""
    await logger_client().request("POST", "/accounts/me", owner)


@router.get("/me/closed-tips")
async def list_closed_tips(owner: CurrentOwner) -> Any:
    """The tips of the app that this person already closed."""
    return await logger_client().request("GET", "/closed-tips", owner)


@router.put("/me/closed-tips/{tip}", status_code=204)
async def close_tip(
    owner: CurrentOwner, tip: Annotated[str, Path(pattern=r"^[a-z][a-z0-9-]{0,59}$")]
) -> None:
    await logger_client().request("POST", "/closed-tips", owner, json={"tip": tip})


@router.delete("/me/closed-tips", status_code=204)
async def show_all_tips(owner: CurrentOwner) -> None:
    await logger_client().request("DELETE", "/closed-tips", owner)


@router.get("/me/usage")
async def get_usage(owner: CurrentOwner) -> Any:
    """How much the account uses, how much it can, and its credits."""
    usage, balance = await asyncio.gather(
        logger_client().request("GET", "/usage", owner),
        credits_client().request("GET", "/me", owner),
    )
    return {**usage, **balance}


@router.get("/me/credits")
async def get_credit_history(
    owner: CurrentOwner, limit: int = 20, offset: int = 0
) -> Any:
    """Where the credits of the account came from and went to."""
    params = {"limit": limit, "offset": offset}
    return await credits_client().request("GET", "/me/history", owner, params=params)
