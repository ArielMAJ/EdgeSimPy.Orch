from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body

from src.services.clients import logger_client
from src.utils.dependencies import CurrentOwner

router = APIRouter()


@router.get("")
async def list_scenarios(owner: CurrentOwner, limit: int = 50, offset: int = 0) -> Any:
    return await logger_client().request(
        "GET", "/scenarios", owner, params={"limit": limit, "offset": offset}
    )


@router.post("", status_code=201)
async def create_scenario(owner: CurrentOwner, data: dict = Body()) -> Any:
    return await logger_client().request("POST", "/scenarios", owner, json=data)


@router.get("/{uuid}")
async def get_scenario(owner: CurrentOwner, uuid: UUID) -> Any:
    return await logger_client().request("GET", f"/scenarios/{uuid}", owner)


@router.patch("/{uuid}")
async def update_scenario(owner: CurrentOwner, uuid: UUID, data: dict = Body()) -> Any:
    return await logger_client().request(
        "PATCH", f"/scenarios/{uuid}", owner, json=data
    )


@router.delete("/{uuid}", status_code=204)
async def delete_scenario(owner: CurrentOwner, uuid: UUID) -> None:
    await logger_client().request("DELETE", f"/scenarios/{uuid}", owner)
