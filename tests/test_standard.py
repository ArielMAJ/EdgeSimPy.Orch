"""The algorithms that come with the system, and the tips that people closed."""

import pytest
from fastapi import HTTPException

from src.entrypoints import accounts, algorithms
from src.services import standard_service
from src.services.catalog_service import CatalogService
from src.services.standard_service import StandardService

pytestmark = pytest.mark.anyio

FROM_SIMULATOR = [{"id": "ignis", "version": 2}]
FROM_CATALOG = [{"id": "thea", "version": 2, "license": "GPL-3.0"}]
FROM_LOGGER = [{"uuid": "1", "standard": "thea"}]


class FakeService:
    def __init__(self, answer):
        self.calls, self.answer, self.error = [], answer, None

    async def request(self, method, path, owner=None, json=None, params=None):
        self.calls.append((method, path, json))
        if self.error:
            raise self.error
        return self.answer


@pytest.fixture
def others(monkeypatch):
    logger, simulator = FakeService(FROM_LOGGER), FakeService(FROM_SIMULATOR)
    for module in (algorithms, accounts, standard_service):
        monkeypatch.setattr(module, "logger_client", lambda: logger)
    monkeypatch.setattr(standard_service, "simulator_client", lambda: simulator)
    monkeypatch.setattr(StandardService, "_next_time", 0.0)
    monkeypatch.setattr(CatalogService, "_known", FROM_CATALOG)
    return logger, simulator


async def test_the_news_are_brought_once(client, others):
    logger, simulator = others
    for _ in range(3):
        response = await client.get("/algorithms/standard")
        assert response.json() == FROM_LOGGER
    assert len(simulator.calls) == 1
    brought = [call for call in logger.calls if call[0] == "PUT"]
    path = "/algorithms/standard"
    assert brought == [("PUT", path, FROM_SIMULATOR), ("PUT", path, FROM_CATALOG)]


async def test_without_the_simulator_the_known_ones_work(client, others):
    logger, simulator = others
    simulator.error = HTTPException(502, "Simulator is not available")
    assert (await client.get("/algorithms/standard")).json() == FROM_LOGGER
    simulator.error = None
    # Not at once, or everyone would wait for it
    await client.get("/algorithms/standard")
    assert len(simulator.calls) == 1
    StandardService._next_time = 0.0
    await client.get("/algorithms/standard")
    assert len(simulator.calls) == 2


async def test_a_tip_can_not_change_the_address(client, others):
    logger, _ = others
    assert (await client.put("/accounts/me/closed-tips/editor")).status_code == 204
    assert logger.calls == [("POST", "/closed-tips", {"tip": "editor"})]
    for tip in ("..%2Flimits", "a%3Fx", "A", "a" * 61):
        path = f"/accounts/me/closed-tips/{tip}"
        assert (await client.put(path)).status_code in (404, 422), tip
    assert len(logger.calls) == 1
