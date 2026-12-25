"""
What EdgeSimPy has in ARTA.Credits, which any project can use. What a run is, who is an
admin and what people read when they have no credits are only known here.
"""

from typing import Any
from uuid import UUID

from fastapi import HTTPException, status

from src.services.clients import credits_client
from src.utils.dependencies import Owner

RUN = "run"
TEXTS = {
    "NO_CREDITS": "You have no credits left. Each simulation uses one.",
    "ALREADY_CHARGED": "This simulation was already started",
    "OWNER_DAILY_LIMIT": "You reached the limit of today. Try again tomorrow.",
    "PROJECT_DAILY_LIMIT": "There were too many simulations today. Try again tomorrow.",
}
SAME_FOR_ALL = ("defaults", "used_today")
"""What comes with the rules and isn't one of them"""


class CreditService:
    @staticmethod
    async def charge(owner: Owner, run_uuid: UUID) -> None:
        if owner.unlimited:
            return
        body = {"owner": {"id": str(owner.id)}, "action": RUN}
        await _ask("POST", _use(run_uuid), body)

    @staticmethod
    async def refund(owner: Owner, run_uuid: UUID) -> None:
        if owner.unlimited:
            return
        await _ask("POST", f"{_use(run_uuid)}/refund", {"owner": str(owner.id)})

    @staticmethod
    async def balance(owner: Owner) -> dict:
        if owner.unlimited:
            return {"credits": None}
        return _balance(await _ask("GET", _owner(owner.id)))

    @staticmethod
    async def balances(ids: list[int]) -> dict[int, int]:
        owners = [{"id": str(id)} for id in ids]
        found = await _ask("POST", "/owners/search", {"owners": owners})
        return {int(owner["id"]): _balance(owner)["credits"] for owner in found}

    @staticmethod
    async def history(owner_id: int, limit: int, offset: int) -> list[dict]:
        lines = await credits_client().request(
            "GET",
            f"{_owner(owner_id)}/history",
            params={"limit": limit, "offset": offset},
        )
        return [
            {
                "id": line["id"],
                "amount": line["amount"] - line["allowance"],
                "reason": RUN if line["reason"] == "use" else line["reason"],
                "created_at": line["created_at"],
            }
            for line in lines
        ]

    @staticmethod
    async def give(admin: Owner, owner_id: int, amount: Any) -> dict:
        # The first time, it gets its first credits, which can also be taken back
        await _ask("GET", _owner(owner_id))
        gift = {"amount": amount, "given_by": str(admin.id)}
        await _ask("POST", f"{_owner(owner_id)}/gifts", gift)
        return _balance(await _ask("GET", _owner(owner_id)))

    @staticmethod
    async def settings() -> dict:
        return _settings(await _ask("GET", "/rules"))

    @staticmethod
    async def change_settings(admin: Owner, starting_credits: int) -> dict:
        rules = await _ask("GET", "/rules")
        kept = {key: rules[key] for key in rules if key not in SAME_FOR_ALL}
        new = {"starting_credits": starting_credits, "changed_by": str(admin.id)}
        return _settings(await _ask("PUT", "/rules", {**kept, **new}))


def require_admin(owner: Owner) -> None:
    """ARTA.Credits does what the project asks, so it is checked here."""
    if not owner.unlimited:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only admins can do this")


def _owner(id: int) -> str:
    """Its address. Only a number can be in it, whatever arrived."""
    return f"/owners/{int(id)}"


def _use(run_uuid: UUID) -> str:
    """The same, for what a run costs."""
    return f"/uses/{UUID(str(run_uuid))}"


def _balance(owner: dict) -> dict:
    """The free ones too, as for who uses them they are the same."""
    return {"credits": owner["credits"] + owner["allowance_left"]}


def _settings(rules: dict) -> dict:
    return {
        "starting_credits": rules["starting_credits"],
        "default_starting_credits": rules["defaults"]["starting_credits"],
    }


async def _ask(method: str, path: str, json: Any = None) -> Any:
    try:
        return await credits_client().request(method, path, json=json)
    except HTTPException as error:
        if isinstance(error.detail, dict):
            error.detail = TEXTS.get(error.detail.get("code"), "This was refused")
        raise
