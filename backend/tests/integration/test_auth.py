import hashlib

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from refundry.core.config import Settings
from refundry.core.errors import ErrorCode
from refundry.core.security import SESSION_COOKIE
from refundry.modules.auth import service
from tests.clock import FakeClock
from tests.integration.conftest import SignIn
from tests.integration.helpers import API, assert_error, ok

LOGIN = f"{API}/auth/login"
DEMO = f"{API}/auth/demo"
LOGOUT = f"{API}/auth/logout"
ME = f"{API}/auth/me"
WRONG = {"username": "asha", "password": "wrong"}
RIGHT = {"username": "asha", "password": "staff-pass"}


def test_login_sets_a_safe_cookie_and_stores_only_its_hash(
    visitor: TestClient, owner: Engine
) -> None:
    response = visitor.post(LOGIN, json={**RIGHT, "username": " Asha "})
    body = ok(response)
    assert body["user"]["username"] == "asha"
    assert body["user"]["role"] == "STAFF"
    cookie = response.headers["Set-Cookie"].lower()
    for part in ("httponly", "secure", "samesite=lax", "path=/", "max-age=28800"):
        assert part in cookie.split("; ")
    token = visitor.cookies[SESSION_COOKIE]
    assert token not in response.text
    with owner.connect() as connection:
        stored = connection.execute(text("SELECT token_hash FROM sessions")).scalar_one()
    assert stored == hashlib.sha256(token.encode()).digest()
    # A reload gets the same CSRF token.
    assert ok(visitor.get(ME)) == body


def test_unknown_user_and_wrong_password_look_the_same(
    visitor: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    checked: list[str] = []
    verify = service._hasher.verify

    class Spy:
        def verify(self, password_hash: str, password: str) -> bool:
            checked.append(password_hash.rsplit("$", 2)[0])
            return verify(password_hash, password)

    monkeypatch.setattr(service, "_hasher", Spy())
    errors = [
        assert_error(
            visitor.post(LOGIN, json={**WRONG, "username": name}), ErrorCode.INVALID_CREDENTIALS
        )
        for name in ("asha", "nobody")
    ]
    assert errors[0]["message"] == errors[1]["message"]
    # Both cost one hash check with the same settings.
    assert len(checked) == 2
    assert checked[0] == checked[1]


@pytest.mark.parametrize("origin", [None, "null", "http://localhost:5173.evil.test"])
def test_login_needs_our_origin(visitor: TestClient, origin: str | None) -> None:
    del visitor.headers["Origin"]
    headers = {} if origin is None else {"Origin": origin}
    assert_error(visitor.post(LOGIN, json=RIGHT, headers=headers), ErrorCode.CSRF_FAILED)
    assert_error(visitor.post(LOGIN, content=b"{", headers=headers), ErrorCode.CSRF_FAILED)


def test_lockout(visitor: TestClient, clock: FakeClock) -> None:
    for _ in range(5):
        assert_error(visitor.post(LOGIN, json=WRONG), ErrorCode.INVALID_CREDENTIALS)
        clock.advance(minutes=1)
    # Even the right password waits.
    response = visitor.post(LOGIN, json=RIGHT)
    assert_error(response, ErrorCode.TOO_MANY_ATTEMPTS)
    assert response.headers["Retry-After"] == "600"
    clock.advance(minutes=10)
    ok(visitor.post(LOGIN, json=RIGHT))


def test_logout_ends_only_this_session(sign_in: SignIn, app: FastAPI) -> None:
    first, second = sign_in("asha"), sign_in("asha")
    token = first.cookies[SESSION_COOKIE]
    response = first.post(LOGOUT)
    assert (response.status_code, response.content) == (204, b"")
    assert SESSION_COOKIE not in first.cookies
    ok(second.get(ME))
    replay = TestClient(app, base_url="https://testserver", cookies={SESSION_COOKIE: token})
    assert_error(replay.get(ME), ErrorCode.NOT_AUTHENTICATED)


def test_session_ends_after_eight_hours(sign_in: SignIn, clock: FakeClock, owner: Engine) -> None:
    client = sign_in("asha")
    clock.advance(hours=7, minutes=59)
    ok(client.get(ME))
    clock.advance(minutes=1)
    assert_error(client.get(ME), ErrorCode.NOT_AUTHENTICATED)
    # The next sign-in clears it away.
    sign_in("meera")
    with owner.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM sessions")).scalar_one() == 1


@pytest.fixture
def open_demo(app: FastAPI, settings: Settings) -> None:
    app.state.settings = settings.model_copy(update={"demo_access": True})


def test_demo_is_closed_unless_switched_on(visitor: TestClient) -> None:
    assert Settings.model_fields["demo_access"].default is False
    assert_error(visitor.post(DEMO, json={"role": "STAFF"}), ErrorCode.NOT_FOUND)
    assert SESSION_COOKIE not in visitor.cookies


@pytest.mark.usefixtures("open_demo")
def test_demo_switches_role_and_ends_the_session_before(visitor: TestClient, owner: Engine) -> None:
    for role in ("STAFF", "APPROVER"):
        response = visitor.post(DEMO, json={"role": role})
        body = ok(response)
        assert body["user"]["role"] == role
        for part in ("httponly", "secure", "samesite=lax"):
            assert part in response.headers["Set-Cookie"].lower().split("; ")
        assert ok(visitor.get(ME)) == body
        with owner.connect() as connection:
            assert connection.execute(text("SELECT count(*) FROM sessions")).scalar_one() == 1


@pytest.mark.usefixtures("open_demo")
def test_demo_needs_our_origin_and_a_real_role(visitor: TestClient) -> None:
    assert_error(visitor.post(DEMO, json={"role": "OWNER"}), ErrorCode.VALIDATION_FAILED)
    headers = {"Origin": "https://evil.test"}
    assert_error(visitor.post(DEMO, json={"role": "STAFF"}, headers=headers), ErrorCode.CSRF_FAILED)
