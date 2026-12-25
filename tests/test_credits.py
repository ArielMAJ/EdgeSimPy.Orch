"""What the app needs from ARTA.Credits, and who can ask for it."""

import pytest

from src.entrypoints import accounts, admin
from src.services import credit_service

pytestmark = pytest.mark.anyio

ADMIN = {"X-OWNER-UNLIMITED": "true"}
RULES = {"starting_credits": 10, "allowance": 2, "prices": {"run": 1}}
ADMIN_PATH = ""
OWNER = {"id": "9", "credits": 5, "allowance_left": 2}
LINE = {"id": 1, "created_at": "2026-12-25T12:00:00", "action": "run"}


class FakeCredits:
    def __init__(self):
        self.calls = []

    async def request(self, method, path, owner=None, json=None, params=None):
        assert owner is None, "Names and emails stay here"
        self.calls.append((method, path, json))
        if path == "/rules":
            return {**(json or RULES), "defaults": RULES, "used_today": 3}
        if path.endswith("/history"):
            return [
                {**LINE, "amount": 0, "allowance": 1, "reason": "use"},
                {**LINE, "amount": 1, "allowance": 0, "reason": "refund"},
            ]
        return [OWNER] if path == "/owners/search" else OWNER


class FakeLogger:
    async def request(self, method, path, owner=None, json=None, params=None):
        return [{"id": 9, "name": "Ana"}] if path == "/people" else {"from": "logger"}


@pytest.fixture
def credits(monkeypatch):
    fake = FakeCredits()
    monkeypatch.setattr(credit_service, "credits_client", lambda: fake)
    for module in (accounts, admin):
        monkeypatch.setattr(module, "logger_client", FakeLogger)
    return fake


async def test_the_free_ones_are_credits_too(client, credits):
    usage = (await client.get("/accounts/me/usage")).json()
    assert usage == {"from": "logger", "credits": 7}
    lines = (await client.get("/accounts/me/credits")).json()
    assert [(line["reason"], line["amount"]) for line in lines] == [
        ("run", -1),
        ("refund", 1),
    ]


async def test_admins_have_no_balance(client, credits):
    usage = (await client.get("/accounts/me/usage", headers=ADMIN)).json()
    assert usage["credits"] is None
    assert not credits.calls


async def test_only_admins(client, credits):
    limits = {"limits": {}, "starting_credits": 1}
    for method, path, body in (
        ("GET", "/limits", None),
        ("PUT", "/limits", limits),
        ("GET", "/people", None),
        ("POST", "/people/9/credits", {"amount": 5}),
        ("GET", "/people/9/credits", None),
    ):
        path = f"{ADMIN_PATH}{path}"
        assert (await client.request(method, path, json=body)).status_code == 403
    assert not credits.calls


async def test_admins_see_and_give(client, credits):
    people = await client.get(f"{ADMIN_PATH}/people", headers=ADMIN)
    assert people.json() == [{"id": 9, "name": "Ana", "credits": 7}]
    path = f"{ADMIN_PATH}/people/9/credits"
    given = await client.post(path, json={"amount": 5}, headers=ADMIN)
    assert given.json() == {"credits": 7}
    gift = {"amount": 5, "given_by": "7"}
    assert ("POST", "/owners/9/gifts", gift) in credits.calls


async def test_changing_one_rule_keeps_the_others(client, credits):
    body = {"limits": {}, "starting_credits": 20}
    changed = await client.put(f"{ADMIN_PATH}/limits", json=body, headers=ADMIN)
    assert changed.json() == {
        "from": "logger",
        "starting_credits": 20,
        "default_starting_credits": 10,
    }
    sent = {**RULES, "starting_credits": 20, "changed_by": "7"}
    assert credits.calls[-1] == ("PUT", "/rules", sent)
