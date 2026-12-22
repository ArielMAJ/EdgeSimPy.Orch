from uuid import UUID

from fastapi import HTTPException
from loguru import logger

from src.schemas.run_links import RunLinks
from src.services.clients import logger_client, simulator_client
from src.services.http_service import NotDeliveredException
from src.utils.dependencies import Owner


class RunService:
    @staticmethod
    async def start(owner: Owner, run_uuid: UUID, links: RunLinks) -> dict:
        """Hands a run to the simulator. Each run can be started only once."""
        run = await logger_client().request("POST", f"/runs/{run_uuid}/claim", owner)
        try:
            await simulator_client().request(
                "POST",
                "/simulation/runs",
                json={
                    "run_uuid": str(run_uuid),
                    "owner_id": owner.id,
                    **{
                        key: run[key]
                        for key in ("algorithm", "max_steps", "seed", "stop_when_placed")
                    },
                    **links.model_dump(mode="json"),
                },
            )
        except HTTPException as error:
            if _never_started(error):
                await RunService._mark_as_failed(owner, run_uuid, error)
        return await logger_client().request("GET", f"/runs/{run_uuid}", owner)

    @staticmethod
    async def _mark_as_failed(
        owner: Owner, run_uuid: UUID, error: HTTPException
    ) -> None:
        logger.error(f"Run {run_uuid} was not accepted: {error.detail}")
        reason = (
            error.detail
            if isinstance(error.detail, str)
            else "the simulator refused the run's settings"
        )
        await logger_client().request(
            "PATCH",
            f"/runs/{run_uuid}",
            owner,
            json={"status": "failed", "error": f"Could not start: {reason}."},
        )


def _never_started(error: HTTPException) -> bool:
    """
    Whether it is certain that the simulator isn't working on the run. When it isn't
    certain, such as after a timeout, the run is left alone: the simulator reports how
    it ends, and the Logger gives up on it if there is no news.
    """
    return error.status_code < 500 or isinstance(error, NotDeliveredException)
