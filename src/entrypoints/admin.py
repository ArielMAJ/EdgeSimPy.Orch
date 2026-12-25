"""What only admins can do. The other services check it."""

import asyncio
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body

from src.services.clients import credits_client, logger_client
from src.utils.dependencies import CurrentOwner

router = APIRouter()


@router.get("/limits")
async def get_limits(admin: CurrentOwner) -> Any:
    limits, credits = await asyncio.gather(
        logger_client().request("GET", "/limits", admin),
        credits_client().request("GET", "/settings", admin),
    )
    return {**limits, **credits}


@router.put("/limits")
async def change_limits(
    admin: CurrentOwner,
    limits: dict = Body(embed=True),
    starting_credits: int = Body(embed=True),
) -> Any:
    # One after the other, so nothing changes in the second if the first is refused
    changed = await logger_client().request("PUT", "/limits", admin, json=limits)
    credits = await credits_client().request(
        "PUT", "/settings", admin, json={"starting_credits": starting_credits}
    )
    return {**changed, **credits}


@router.get("/people")
async def search_people(
    admin: CurrentOwner, search: str = "", limit: int = 50, offset: int = 0
) -> Any:
    """Accounts by name, email or number, with the credits of each one."""
    params = {"search": search, "limit": limit, "offset": offset}
    people = await logger_client().request("GET", "/people", admin, params=params)
    if not people:
        return []
    ids = [person["id"] for person in people]
    found = await credits_client().request(
        "POST", "/balances", admin, json={"owner_ids": ids}
    )
    return [
        {**person, "credits": found["balances"][str(person["id"])]} for person in people
    ]


@router.post("/people/{id}/credits")
async def give_credits(admin: CurrentOwner, id: int, data: dict = Body()) -> Any:
    """Gives credits or, with a negative amount, takes them back."""
    return await credits_client().request(
        "POST", f"/accounts/{id}/gifts", admin, json=data
    )


@router.get("/people/{id}/credits")
async def get_credits_of(
    admin: CurrentOwner, id: int, limit: int = 20, offset: int = 0
) -> Any:
    params = {"limit": limit, "offset": offset}
    return await credits_client().request(
        "GET", f"/accounts/{id}/history", admin, params=params
    )


@router.get("/grants")
async def list_grants(admin: CurrentOwner) -> Any:
    """People with a guaranteed place or limits of their own."""
    return await logger_client().request("GET", "/grants", admin)


@router.post("/grants")
async def save_grant(admin: CurrentOwner, data: dict = Body()) -> Any:
    return await logger_client().request("POST", "/grants", admin, json=data)


@router.delete("/grants/{id}", status_code=204)
async def delete_grant(admin: CurrentOwner, id: int) -> None:
    await logger_client().request("DELETE", f"/grants/{id}", admin)


@router.get("/publications")
async def list_publications(
    admin: CurrentOwner, limit: int = 50, offset: int = 0
) -> Any:
    """The algorithms waiting for an admin."""
    params = {"limit": limit, "offset": offset}
    return await logger_client().request("GET", "/publications", admin, params=params)


@router.post("/publications/{uuid}/decision")
async def decide(admin: CurrentOwner, uuid: UUID, data: dict = Body()) -> Any:
    return await logger_client().request(
        "POST", f"/publications/{uuid}/decision", admin, json=data
    )
