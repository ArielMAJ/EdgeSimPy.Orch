from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body

from src.services.clients import logger_client
from src.utils.dependencies import OwnerId

router = APIRouter()


@router.get("")
async def list_scenarios(owner_id: OwnerId, limit: int = 50, offset: int = 0) -> Any:
    return await logger_client().request(
        "GET", "/scenarios", owner_id, params={"limit": limit, "offset": offset}
    )


@router.post("", status_code=201)
async def create_scenario(owner_id: OwnerId, data: dict = Body()) -> Any:
    return await logger_client().request("POST", "/scenarios", owner_id, json=data)


@router.get("/{uuid}")
async def get_scenario(owner_id: OwnerId, uuid: UUID) -> Any:
    return await logger_client().request("GET", f"/scenarios/{uuid}", owner_id)


@router.patch("/{uuid}")
async def update_scenario(owner_id: OwnerId, uuid: UUID, data: dict = Body()) -> Any:
    return await logger_client().request(
        "PATCH", f"/scenarios/{uuid}", owner_id, json=data
    )


@router.delete("/{uuid}", status_code=204)
async def delete_scenario(owner_id: OwnerId, uuid: UUID) -> None:
    await logger_client().request("DELETE", f"/scenarios/{uuid}", owner_id)
