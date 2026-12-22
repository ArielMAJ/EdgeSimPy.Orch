from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException

from src.services import run_service

pytestmark = pytest.mark.anyio

RUN = {"algorithm": "smms", "max_steps": 60, "seed": 1, "stop_when_placed": False}
LINKS = {
    "input_url": "https://files.test/in",
    "trace_upload_url": "https://files.test/trace",
    "metrics_upload_url": "https://files.test/metrics",
}


class FakeService:
    def __init__(self, error: HTTPException | None = None):
        self.calls, self.error = [], error

    async def request(self, method, path, owner_id=None, json=None, params=None):
        self.calls.append((method, path.rsplit("/", 1)[-1], json))
        if self.error:
            raise self.error
        return RUN


@pytest.fixture
def services(monkeypatch):
    def install(simulator_error=None):
        logger, simulator = FakeService(), FakeService(simulator_error)
        monkeypatch.setattr(run_service, "logger_client", lambda: logger)
        monkeypatch.setattr(run_service, "simulator_client", lambda: simulator)
        return logger, simulator

    return install


async def test_simulator_receives_links_and_settings(client, services):
    logger, simulator = services()
    response = await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert response.status_code == 200
    body = simulator.calls[0][2]
    assert body["owner_id"] == 7
    assert body["algorithm"] == "smms"
    assert body["input_url"] == LINKS["input_url"]
    assert [call[0] for call in logger.calls] == ["POST", "GET"]


async def test_refused_run_is_marked_as_failed(client, services):
    logger, _ = services(HTTPException(502, "Simulator is not available"))
    assert (await client.post(f"/runs/{uuid4()}/start", json=LINKS)).is_success
    patch = next(call for call in logger.calls if call[0] == "PATCH")
    assert patch[2]["status"] == "failed"
    assert "Simulator is not available" in patch[2]["error"]


async def test_slow_run_is_left_alone(client, services):
    error = HTTPException(502, "Simulator is not available")
    error.__cause__ = httpx.ReadTimeout("slow")
    logger, _ = services(error)
    await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert not [call for call in logger.calls if call[0] == "PATCH"]


async def test_api_key_is_required(client):
    response = await client.get("/runs", headers={"API-KEY": "wrong"})
    assert response.status_code == 401
