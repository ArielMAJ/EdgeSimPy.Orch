"""What only admins can do. The Logger checks it, as it does with every limit."""

from typing import Any

from fastapi import APIRouter, Body

from src.services.clients import logger_client
from src.utils.dependencies import CurrentOwner

router = APIRouter()


@router.get("/limits")
async def get_limits(admin: CurrentOwner) -> Any:
    return await logger_client().request("GET", "/limits", admin)


@router.put("/limits")
async def change_limits(admin: CurrentOwner, data: dict = Body()) -> Any:
    return await logger_client().request("PUT", "/limits", admin, json=data)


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
