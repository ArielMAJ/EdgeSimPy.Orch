"""The algorithms that come with the system, and the tips that people closed."""

import pytest
from fastapi import HTTPException

from src.configs.envs import Config
from src.entrypoints import accounts, algorithms
from src.services import standard_service
from src.services.catalog_service import CatalogService
from src.services.standard_service import StandardService

pytestmark = pytest.mark.anyio

CATALOGS = {
    "https://own": [{"id": "ignis", "version": 1}],
    "https://gpl": [{"id": "thea", "version": 1, "license": "GPL-3.0"}],
}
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
    """The Logger, the catalogs that were read, and the ones that fail."""
    logger, read, broken = FakeService(FROM_LOGGER), [], set()

    async def read_catalog(url):
        read.append(url)
        if url in broken:
            raise HTTPException(502, "The catalog is not available")
        return CATALOGS[url]

    for module in (algorithms, accounts, standard_service):
        monkeypatch.setattr(module, "logger_client", lambda: logger)
    monkeypatch.setattr(StandardService, "_next_time", 0.0)
    monkeypatch.setattr(CatalogService, "algorithms", read_catalog)
    # The one in the middle has no commit yet
    monkeypatch.setattr(Config, "CATALOGS", ("https://own", "", "https://gpl"))
    return logger, read, broken


def brought(logger):
    return [json for method, _, json in logger.calls if method == "PUT"]


async def test_the_news_are_brought_once(client, others):
    logger, read, _ = others
    for _ in range(3):
        response = await client.get("/algorithms/standard")
        assert response.json() == FROM_LOGGER
    # In the order that people see them
    assert read == ["https://own", "https://gpl"]
    assert brought(logger) == list(CATALOGS.values())


@pytest.mark.parametrize("fails", CATALOGS)
async def test_a_catalog_that_fails_does_not_stop_the_other(client, others, fails):
    logger, read, broken = others
    broken.add(fails)
    assert (await client.get("/algorithms/standard")).json() == FROM_LOGGER
    others_of = [items for url, items in CATALOGS.items() if url != fails]
    assert brought(logger) == others_of
    broken.clear()
    # Not at once, or everyone would wait for it
    await client.get("/algorithms/standard")
    assert len(read) == 2
    StandardService._next_time = 0.0
    await client.get("/algorithms/standard")
    assert brought(logger) == [*others_of, *CATALOGS.values()]


async def test_a_tip_can_not_change_the_address(client, others):
    logger, *_ = others
    assert (await client.put("/accounts/me/closed-tips/editor")).status_code == 204
    assert logger.calls == [("POST", "/closed-tips", {"tip": "editor"})]
    for tip in ("..%2Flimits", "a%3Fx", "A", "a" * 61):
        path = f"/accounts/me/closed-tips/{tip}"
        assert (await client.put(path)).status_code in (404, 422), tip
    assert len(logger.calls) == 1
