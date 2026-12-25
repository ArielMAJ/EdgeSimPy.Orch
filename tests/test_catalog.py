"""The algorithms that are in another repository, with a license of their own."""

import json

import httpx
import pytest
from fastapi import HTTPException

from src.configs.envs import Config
from src.services import catalog_service
from src.services.catalog_service import CatalogService

pytestmark = pytest.mark.anyio

THEA = {"id": "thea", "version": 2, "license": "GPL-3.0"}


@pytest.fixture
def repository(monkeypatch):
    """What each address answers, and the ones that were asked."""
    files, asked = {"/a/algorithms.json": [THEA], "/a/algorithms/thea.py": "code"}, []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.path)
        found = files.get(request.url.path)
        if isinstance(found, int):
            return httpx.Response(found)
        text = found if isinstance(found, str) else json.dumps(found)
        return httpx.Response(200 if found else 404, text=text)

    client = httpx.AsyncClient
    monkeypatch.setattr(
        catalog_service.httpx,
        "AsyncClient",
        lambda **_: client(transport=httpx.MockTransport(answer)),
    )
    monkeypatch.setattr(Config, "ALGORITHMS_URL", "https://example.com/a")
    monkeypatch.setattr(CatalogService, "_known", None)
    return files, asked


async def test_it_is_read_once_with_the_code(repository):
    _, asked = repository
    for _ in range(3):
        assert await CatalogService.algorithms() == [{**THEA, "code": "code"}]
    assert asked == ["/a/algorithms.json", "/a/algorithms/thea.py"]


async def test_an_id_can_not_change_the_address(repository):
    files, asked = repository
    for wrong in ("../thea", "thea/..", "Thea", "", "a" * 41):
        files["/a/algorithms.json"] = [{**THEA, "id": wrong}]
        with pytest.raises(HTTPException):
            await CatalogService.algorithms()
    assert set(asked) == {"/a/algorithms.json"}


async def test_what_is_missing_or_too_large_is_not_kept(repository):
    files, _ = repository
    for wrong in (None, "x" * 400_001):
        files["/a/algorithms/thea.py"] = wrong
        with pytest.raises(HTTPException):
            await CatalogService.algorithms()
    files["/a/algorithms/thea.py"] = "code"
    assert len(await CatalogService.algorithms()) == 1


async def test_it_insists_when_the_other_side_is_busy(repository, monkeypatch):
    monkeypatch.setattr(catalog_service, "WAITS", (0, 0, 0))
    files, asked = repository
    files["/a/algorithms.json"] = 429
    with pytest.raises(HTTPException):
        await CatalogService.algorithms()
    assert len(asked) == 3
    files["/a/algorithms.json"] = [THEA]
    assert len(await CatalogService.algorithms()) == 1


async def test_it_can_be_off(repository, monkeypatch):
    monkeypatch.setattr(Config, "ALGORITHMS_URL", "")
    assert await CatalogService.algorithms() == []
