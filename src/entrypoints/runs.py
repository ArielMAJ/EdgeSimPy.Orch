from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body

from src.schemas.run_links import RunLinks
from src.services.clients import logger_client, simulator_client
from src.services.run_service import RunService
from src.utils.dependencies import CurrentOwner

router = APIRouter()


@router.get("/algorithms")
async def list_algorithms() -> Any:
    """Algorithms the simulator can run."""
    return await simulator_client().request("GET", "/simulation/algorithms")


@router.get("")
async def list_runs(
    owner: CurrentOwner,
    limit: int = 50,
    offset: int = 0,
    scenario_uuid: UUID | None = None,
) -> Any:
    return await logger_client().request(
        "GET",
        "/runs",
        owner,
        params={"limit": limit, "offset": offset, "scenario_uuid": scenario_uuid},
    )


@router.post("", status_code=201)
async def create_run(owner: CurrentOwner, data: dict = Body()) -> Any:
    """Registers a run without starting it."""
    return await logger_client().request("POST", "/runs", owner, json=data)


@router.get("/{uuid}")
async def get_run(owner: CurrentOwner, uuid: UUID) -> Any:
    return await logger_client().request("GET", f"/runs/{uuid}", owner)


@router.post("/{uuid}/start")
async def start_run(owner: CurrentOwner, uuid: UUID, links: RunLinks) -> Any:
    """Starts a registered run and returns its current state."""
    return await RunService.start(owner, uuid, links)


@router.delete("/{uuid}", status_code=204)
async def delete_run(owner: CurrentOwner, uuid: UUID) -> None:
    await logger_client().request("DELETE", f"/runs/{uuid}", owner)
