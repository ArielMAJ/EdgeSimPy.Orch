from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body

from src.services.clients import logger_client
from src.utils.dependencies import CurrentOwner


def add_sharing(router: APIRouter, path: str) -> None:
    """The same two endpoints for everything that can be shared."""

    @router.get("/{uuid}/sharing")
    async def get_sharing(owner: CurrentOwner, uuid: UUID) -> Any:
        return await logger_client().request("GET", f"{path}/{uuid}/sharing", owner)

    @router.put("/{uuid}/sharing")
    async def change_sharing(
        owner: CurrentOwner, uuid: UUID, data: dict = Body()
    ) -> Any:
        return await logger_client().request(
            "PUT", f"{path}/{uuid}/sharing", owner, json=data
        )
