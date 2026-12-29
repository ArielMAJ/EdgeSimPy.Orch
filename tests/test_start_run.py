from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException

from src.services import credit_service, http_service, run_service
from src.services.http_service import HttpService, NotDeliveredException
from src.utils import vercel_identity
from src.utils.dependencies import Owner

pytestmark = pytest.mark.anyio

CODE = "def algorithm(parameters): pass"
RUN = {"algorithm": "ignis", "max_steps": 60, "seed": 1, "stop_when_placed": False}
LINKS = {
    "input_url": "https://files.test/in",
    "trace_upload_url": "https://files.test/trace",
    "metrics_upload_url": "https://files.test/metrics",
}


class FakeService:
    def __init__(self, error: HTTPException | None = None):
        self.calls, self.error = [], error
        self.answers = {"algorithm": {"name": "Ignis", "version": 1, "code": CODE}}

    async def request(self, method, path, owner_id=None, json=None, params=None):
        self.calls.append((method, path.rsplit("/", 1)[-1], json))
        if self.error and method != "GET":
            raise self.error
        return self.answers.get(self.calls[-1][1], RUN)


@pytest.fixture
def services(monkeypatch):
    def install(simulator_error=None, logger_error=None, credits_error=None):
        logger, simulator = FakeService(logger_error), FakeService(simulator_error)
        install.credits = FakeService(credits_error)
        monkeypatch.setattr(credit_service, "credits_client", lambda: install.credits)
        monkeypatch.setattr(run_service, "REFUND_WAITS", (0, 0))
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
    assert body["algorithm"] == "ignis"
    assert body["input_url"] == LINKS["input_url"]
    # Also of a run that only has the id of one that comes with the system
    assert body["code"] == CODE
    assert [call[0] for call in logger.calls] == ["GET", "POST", "GET"]


async def test_refused_run_is_marked_as_failed(client, services):
    logger, _ = services(NotDeliveredException("Simulator is not available"))
    assert (await client.post(f"/runs/{uuid4()}/start", json=LINKS)).is_success
    patch = next(call for call in logger.calls if call[0] == "PATCH")
    assert patch[2]["status"] == "failed"
    assert "Simulator is not available" in patch[2]["error"]


@pytest.mark.parametrize("status", [502, 504])
async def test_run_that_may_have_started_is_left_alone(client, services, status):
    logger, _ = services(HTTPException(status, "Simulator is not available"))
    await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert not [call for call in logger.calls if call[0] == "PATCH"]


def claims(logger):
    return [call for call in logger.calls if call[1] == "claim"]


def steps(credits):
    """The path of a charge ends with the id of the run."""
    return ["refund" if path == "refund" else "charge" for _, path, _ in credits.calls]


async def test_admins_are_not_charged(client, services):
    services(NotDeliveredException("Simulator is not available"))
    admin = {"X-OWNER-UNLIMITED": "true"}
    await client.post(f"/runs/{uuid4()}/start", json=LINKS, headers=admin)
    assert not services.credits.calls


async def test_what_people_read_when_it_is_refused(client, services):
    services(credits_error=HTTPException(402, {"code": "NO_CREDITS", "price": 1}))
    response = await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert response.json()["detail"].startswith("You have no credits left.")


async def test_a_started_run_is_charged_once(client, services):
    services()
    await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert steps(services.credits) == ["charge"]


async def test_without_credits_nothing_starts(client, services):
    logger, simulator = services(credits_error=HTTPException(402, "No credits left"))
    response = await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert (response.status_code, response.json()["detail"]) == (402, "No credits left")
    assert not claims(logger) and not simulator.calls
    assert steps(services.credits) == ["charge"]


async def test_paid_by_another_request_is_not_refunded(client, services):
    services(credits_error=HTTPException(409, "Already started"))
    response = await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert response.status_code == 409
    assert steps(services.credits) == ["charge"]


async def test_doubtful_charge_is_undone_and_nothing_starts(client, services):
    logger, _ = services(credits_error=HTTPException(502, "Credits is not available"))
    response = await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert response.status_code == 502
    assert not claims(logger)
    assert steps(services.credits) == ["charge", "refund", "refund"]


@pytest.mark.parametrize("status", [403, 409, 502])
async def test_a_run_that_can_not_be_claimed_is_refunded(client, services, status):
    _, simulator = services(logger_error=HTTPException(status, "Limit"))
    response = await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert response.status_code == status
    assert not simulator.calls
    assert steps(services.credits) == ["charge", "refund"]


async def test_only_what_never_started_is_refunded(client, services):
    services(NotDeliveredException("Simulator is not available"))
    await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert steps(services.credits) == ["charge", "refund"]
    services(HTTPException(504, "Simulator is not available"))
    await client.post(f"/runs/{uuid4()}/start", json=LINKS)
    assert steps(services.credits) == ["charge"]


async def test_api_key_is_required(client):
    response = await client.get("/runs", headers={"API-KEY": "wrong"})
    assert response.status_code == 401


async def test_health_is_open_and_documentation_is_not(client):
    no_key = {"API-KEY": ""}
    assert (await client.get("/health", headers=no_key)).status_code == 200
    for path in ("/docs", "/openapi.json"):
        assert (await client.get(path, headers=no_key)).status_code == 404


async def test_browsers_get_no_permission(client):
    response = await client.options(
        "/runs",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert not response.is_success
    assert "access-control-allow-origin" not in response.headers


@pytest.fixture
def answers(monkeypatch):
    """Makes the other service give this answer."""
    received = []
    Client = httpx.AsyncClient

    def install(response: httpx.Response):
        def answer(request):
            received.append(request)
            return response

        monkeypatch.setattr(
            http_service.httpx,
            "AsyncClient",
            lambda **kwargs: Client(transport=httpx.MockTransport(answer), **kwargs),
        )
        return received

    return install


async def test_refused_values_are_not_repeated(answers):
    secret = "https://files.test/in?signature=secret"
    detail = [{"loc": ["body", "input_url"], "msg": "Bad host", "input": secret}]
    answers(httpx.Response(422, json={"detail": detail}))
    with pytest.raises(HTTPException) as error:
        await HttpService("Simulator", "http://test", "key").request("POST", "/")
    assert "secret" not in str(error.value.detail)
    assert "Bad host" in str(error.value.detail)


@pytest.mark.parametrize(
    "response", [httpx.Response(307), httpx.Response(200, text="<html>")]
)
async def test_answers_from_something_else_are_errors(answers, response):
    answers(response)
    with pytest.raises(HTTPException) as error:
        await HttpService("Logger", "http://test", "key").request("GET", "/")
    assert error.value.status_code == 502


async def test_account_is_forwarded(answers):
    received = answers(httpx.Response(204))
    await HttpService("Logger", "http://test", "key").request(
        "GET", "/", Owner(7, True, "jo%C3%A3o@x.com")
    )
    assert received[0].headers["X-OWNER-ID"] == "7"
    assert received[0].headers["X-OWNER-UNLIMITED"] == "true"
    assert received[0].headers["X-OWNER-EMAIL"] == "jo%C3%A3o@x.com"


async def test_vercel_identity_is_forwarded_only_there(answers, monkeypatch):
    received = answers(httpx.Response(200, json={}))

    async def app(scope, receive, send):
        await HttpService("Logger", "http://test", "key").request("GET", "/")

    scope = {"type": "http", "headers": [(b"x-vercel-oidc-token", b"token")]}
    middleware = vercel_identity.VercelIdentityMiddleware(app)
    await middleware(scope, None, None)
    monkeypatch.setattr(vercel_identity, "ON_VERCEL", True)
    await middleware(scope, None, None)
    header = "x-vercel-trusted-oidc-idp-token"
    assert [request.headers.get(header) for request in received] == [None, "token"]


async def test_bypass_secret_goes_only_to_its_service(answers):
    received = answers(httpx.Response(200, json={}))
    for secret in ("", "secret"):
        service = HttpService("Logger", "http://test", "key", bypass_secret=secret)
        await service.request("GET", "/")
    header = "x-vercel-protection-bypass"
    assert [request.headers.get(header) for request in received] == [None, "secret"]


# Algorithms of people


@pytest.fixture
def own(services):
    """A run of someone's algorithm."""
    logger, simulator = services()
    uuid = str(uuid4())
    run = {**RUN, "uuid": uuid, "algorithm": "custom", "algorithm_uuid": str(uuid4())}
    logger.answers = {
        uuid: run,
        "runs": run,
        "claim": run,
        "algorithm": {"name": "Closest", "version": 2, "code": CODE},
    }
    simulator.answers = {"check": []}
    return uuid, logger, simulator


async def test_the_simulator_gets_the_code_of_the_version(client, own):
    uuid, _, simulator = own
    assert (await client.post(f"/runs/{uuid}/start", json=LINKS)).is_success
    assert simulator.calls[0][2]["code"] == CODE


async def test_code_that_can_not_be_seen_any_more_costs_nothing(
    client, own, services, monkeypatch
):
    uuid, logger, simulator = own

    async def refuse(method, path, *_, **__):
        if path.endswith("/algorithm"):
            raise HTTPException(404, "AlgorithmModel not found")
        return logger.answers[uuid]

    monkeypatch.setattr(logger, "request", refuse)
    response = await client.post(f"/runs/{uuid}/start", json=LINKS)
    assert response.status_code == 404
    assert not services.credits.calls and not simulator.calls


async def test_code_with_problems_does_not_become_a_run(client, own):
    uuid, logger, simulator = own
    assert (await client.post("/runs", json={})).status_code == 201
    simulator.answers = {"check": [{"line": 3, "message": "The module os can't be used."}]}
    response = await client.post("/runs", json={})
    assert response.status_code == 409
    assert "Closest can't run. Line 3: The module os" in response.json()["detail"]
    assert logger.calls[-1][:2] == ("DELETE", uuid)
