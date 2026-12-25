"""The algorithms of people. The Logger keeps them, and decides who can see them."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body

from src.entrypoints.sharing import add_sharing
from src.services.clients import logger_client, simulator_client
from src.services.standard_service import StandardService
from src.utils.dependencies import CurrentOwner

router = APIRouter()
add_sharing(router, "/algorithms")


@router.post("/check")
async def check_algorithm(_: CurrentOwner, data: dict = Body()) -> Any:
    """What would stop this code from running. Nothing is saved or run."""
    return await simulator_client().request(
        "POST", "/simulation/algorithms/check", json=data
    )


@router.get("")
async def list_algorithms(
    owner: CurrentOwner,
    limit: int = 50,
    offset: int = 0,
    scope: str | None = None,
    search: str | None = None,
) -> Any:
    return await logger_client().request(
        "GET",
        "/algorithms",
        owner,
        params={"limit": limit, "offset": offset, "scope": scope, "search": search},
    )


@router.get("/standard")
async def list_standard(owner: CurrentOwner) -> Any:
    """The ones that come with the system. Admins also see the ones they hid."""
    await StandardService.bring_news()
    return await logger_client().request(
        "GET", "/algorithms", owner, params={"scope": "standard", "limit": 100}
    )


@router.post("", status_code=201)
async def create_algorithm(owner: CurrentOwner, data: dict = Body()) -> Any:
    return await logger_client().request("POST", "/algorithms", owner, json=data)


@router.get("/{uuid}")
async def get_algorithm(owner: CurrentOwner, uuid: UUID) -> Any:
    return await logger_client().request("GET", f"/algorithms/{uuid}", owner)


@router.patch("/{uuid}")
async def update_algorithm(owner: CurrentOwner, uuid: UUID, data: dict = Body()) -> Any:
    return await logger_client().request(
        "PATCH", f"/algorithms/{uuid}", owner, json=data
    )


@router.delete("/{uuid}", status_code=204)
async def delete_algorithm(owner: CurrentOwner, uuid: UUID) -> None:
    await logger_client().request("DELETE", f"/algorithms/{uuid}", owner)


@router.get("/{uuid}/versions")
async def list_versions(owner: CurrentOwner, uuid: UUID) -> Any:
    return await logger_client().request("GET", f"/algorithms/{uuid}/versions", owner)


@router.post("/{uuid}/versions", status_code=201)
async def save_version(owner: CurrentOwner, uuid: UUID, data: dict = Body()) -> Any:
    return await logger_client().request(
        "POST", f"/algorithms/{uuid}/versions", owner, json=data
    )


@router.get("/{uuid}/versions/{number}")
async def get_version(owner: CurrentOwner, uuid: UUID, number: int) -> Any:
    return await logger_client().request(
        "GET", f"/algorithms/{uuid}/versions/{number}", owner
    )


@router.get("/{uuid}/publication")
async def get_publication(owner: CurrentOwner, uuid: UUID) -> Any:
    return await logger_client().request(
        "GET", f"/algorithms/{uuid}/publication", owner
    )


@router.put("/{uuid}/publication")
async def ask_to_publish(owner: CurrentOwner, uuid: UUID, data: dict = Body()) -> Any:
    return await logger_client().request(
        "PUT", f"/algorithms/{uuid}/publication", owner, json=data
    )


@router.delete("/{uuid}/publication", status_code=204)
async def give_up_publishing(owner: CurrentOwner, uuid: UUID) -> None:
    await logger_client().request("DELETE", f"/algorithms/{uuid}/publication", owner)
