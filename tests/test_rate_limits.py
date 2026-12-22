import pytest

from src.utils import dependencies, rate_limits
from src.utils.rate_limits import RateLimit

pytestmark = pytest.mark.anyio

OWNER = {"X-OWNER-ID": "7"}


async def test_wrong_keys_are_counted(client, monkeypatch):
    monkeypatch.setattr(dependencies, "WRONG_KEYS", RateLimit(2))
    wrong = {"API-KEY": "wrong"}
    answers = [await client.get("/runs/algorithms", headers=wrong) for _ in range(3)]
    assert [answer.status_code for answer in answers] == [401, 401, 429]
    # Who has the right key is not affected
    assert (await client.get("/runs/algorithms", headers=OWNER)).status_code != 429


async def test_each_account_has_its_own_limit(client, monkeypatch):
    monkeypatch.setattr(rate_limits, "ACCOUNT", RateLimit(2))
    answers = [await client.get("/runs/algorithms", headers=OWNER) for _ in range(3)]
    assert answers[1].status_code != 429
    assert answers[2].status_code == 429
    assert int(answers[2].headers["Retry-After"]) > 0
    other = await client.get("/runs/algorithms", headers={"X-OWNER-ID": "8"})
    assert other.status_code != 429
