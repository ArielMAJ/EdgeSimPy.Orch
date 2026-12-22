from uuid import UUID

import httpx
from fastapi import HTTPException
from loguru import logger

from src.schemas.run_links import RunLinks
from src.services.clients import logger_client, simulator_client


class RunService:
    @staticmethod
    async def start(owner_id: int, run_uuid: UUID, links: RunLinks) -> dict:
        """Hands a run to the simulator. Each run can be started only once."""
        run = await logger_client().request("POST", f"/runs/{run_uuid}/claim", owner_id)
        try:
            await simulator_client().request(
                "POST",
                "/simulation/runs",
                json={
                    "run_uuid": str(run_uuid),
                    "owner_id": owner_id,
                    **{
                        key: run[key]
                        for key in ("algorithm", "max_steps", "seed", "stop_when_placed")
                    },
                    **links.model_dump(mode="json"),
                },
            )
        except HTTPException as error:
            if not isinstance(error.__cause__, httpx.ReadTimeout):
                # After a read timeout the simulator may still be working on it
                await RunService._mark_as_failed(owner_id, run_uuid, error)
        return await logger_client().request("GET", f"/runs/{run_uuid}", owner_id)

    @staticmethod
    async def _mark_as_failed(
        owner_id: int, run_uuid: UUID, error: HTTPException
    ) -> None:
        logger.error(f"Run {run_uuid} was not accepted: {error.detail}")
        reason = (
            error.detail
            if isinstance(error.detail, str)
            else "the simulator refused the run's settings"
        )
        try:
            await logger_client().request(
                "PATCH",
                f"/runs/{run_uuid}",
                owner_id,
                json={"status": "failed", "error": f"Could not start: {reason}."},
            )
        except HTTPException as second_error:
            logger.error(f"Could not mark {run_uuid} as failed: {second_error.detail}")
