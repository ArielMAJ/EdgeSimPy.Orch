import asyncio
from uuid import UUID

from fastapi import HTTPException, status
from loguru import logger

from src.schemas.run_links import RunLinks
from src.services.clients import credits_client, logger_client, simulator_client
from src.services.http_service import NotDeliveredException
from src.utils.dependencies import Owner

REFUND_WAITS = (0, 0.5, 2)
"""Seconds before each try"""


class RunService:
    @staticmethod
    async def create(owner: Owner, data: dict) -> dict:
        """Registers a run, unless the simulator would refuse its algorithm."""
        run = await logger_client().request("POST", "/runs", owner, json=data)
        if not run.get("algorithm_uuid"):
            return run
        path = f"/runs/{run['uuid']}"
        algorithm = await logger_client().request("GET", f"{path}/algorithm", owner)
        problems = await simulator_client().request(
            "POST", "/simulation/algorithms/check", json={"code": algorithm["code"]}
        )
        if problems:
            await logger_client().request("DELETE", path, owner)
            first = problems[0]
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"{algorithm['name']} can't run. Line {first['line']}: "
                f"{first['message']}",
            )
        return run

    @staticmethod
    async def start(owner: Owner, run_uuid: UUID, links: RunLinks) -> dict:
        """
        Charges the run and hands it to the simulator. Each run can be started only
        once, and what never started costs nothing.
        """
        code = await RunService._code_of(owner, run_uuid)
        await RunService._charge(owner, run_uuid)
        try:
            run = await logger_client().request(
                "POST", f"/runs/{run_uuid}/claim", owner
            )
        except Exception:
            # Whatever happened, the simulator will not get it
            await RunService._refund(owner, run_uuid)
            raise
        try:
            await simulator_client().request(
                "POST",
                "/simulation/runs",
                json={
                    "run_uuid": str(run_uuid),
                    "owner_id": owner.id,
                    **{
                        key: run[key]
                        for key in (
                            "algorithm",
                            "max_steps",
                            "seed",
                            "stop_when_placed",
                        )
                    },
                    **({"code": code} if code else {}),
                    **links.model_dump(mode="json"),
                },
            )
        except HTTPException as error:
            if _never_started(error):
                await RunService._refund(owner, run_uuid)
                await RunService._mark_as_failed(owner, run_uuid, error)
        return await logger_client().request("GET", f"/runs/{run_uuid}", owner)

    @staticmethod
    async def _code_of(owner: Owner, run_uuid: UUID) -> str | None:
        """
        Of a run of someone's algorithm, nothing for the examples. Asked before charging,
        as it may have been deleted, or closed to this person, since the run was made.
        """
        run = await logger_client().request("GET", f"/runs/{run_uuid}", owner)
        if not run.get("algorithm_uuid"):
            return None
        algorithm = await logger_client().request(
            "GET", f"/runs/{run_uuid}/algorithm", owner
        )
        return algorithm["code"]

    @staticmethod
    async def _charge(owner: Owner, run_uuid: UUID) -> None:
        try:
            await credits_client().request("POST", f"/runs/{run_uuid}/charge", owner)
        except HTTPException as error:
            # Without an answer, it may have been charged. A refusal is certain, and
            # when it was already paid, that belongs to who is starting it.
            if error.status_code >= 500:
                await RunService._refund(owner, run_uuid)
            raise

    @staticmethod
    async def _refund(owner: Owner, run_uuid: UUID) -> None:
        """Repeating it is safe, so it insists before giving up."""
        for wait in REFUND_WAITS:
            await asyncio.sleep(wait)
            try:
                return await credits_client().request(
                    "POST", f"/runs/{run_uuid}/refund", owner
                )
            except HTTPException as error:
                logger.error(f"Run {run_uuid} was not refunded: {error.detail}")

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
