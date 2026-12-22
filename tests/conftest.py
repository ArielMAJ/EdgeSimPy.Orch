import httpx
import pytest

from src.app import get_app
from src.configs.envs import Config


@pytest.fixture(scope="session")
def anyio_backend():
    """This fixture sets up asyncio as the async backend."""
    return "asyncio"


@pytest.fixture
async def client(monkeypatch):
    monkeypatch.setattr(Config, "API_KEY", "test-key")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=get_app()),
        base_url="http://test",
        headers={"API-KEY": "test-key", "X-OWNER-ID": "7"},
    ) as client:
        yield client
