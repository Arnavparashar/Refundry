import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from refundry.core.config import Settings
from refundry.core.errors import ErrorCode
from tests.clock import FakeClock
from tests.integration.helpers import API, CASES, assert_error

ME = f"{API}/auth/me"


@pytest.fixture
def first(app: FastAPI, settings: Settings) -> TestClient:
    app.state.settings = settings.model_copy(
        update={"visitor_requests_per_minute": 4, "visitor_changes_per_minute": 2}
    )
    return TestClient(app, client=("203.0.113.1", 1))


@pytest.fixture
def second(app: FastAPI) -> TestClient:
    return TestClient(app, client=("203.0.113.2", 1))


def test_a_busy_visitor_waits_and_others_do_not(
    first: TestClient, second: TestClient, clock: FakeClock
) -> None:
    clock.advance(seconds=15)
    for _ in range(4):
        assert_error(first.get(ME), ErrorCode.NOT_AUTHENTICATED)
    refused = first.get(ME)
    assert_error(refused, ErrorCode.TOO_MANY_REQUESTS)
    assert refused.headers["Retry-After"] == "45"
    assert_error(second.get(ME), ErrorCode.NOT_AUTHENTICATED)
    assert first.get("/health/ready").status_code == 200
    clock.advance(seconds=45)
    assert_error(first.get(ME), ErrorCode.NOT_AUTHENTICATED)


def test_changes_have_a_lower_limit(first: TestClient) -> None:
    for _ in range(2):
        assert_error(first.post(CASES, json={}), ErrorCode.NOT_AUTHENTICATED)
    assert_error(first.post(CASES, json={}), ErrorCode.TOO_MANY_REQUESTS)
    assert_error(first.get(ME), ErrorCode.NOT_AUTHENTICATED)
