from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient

from refundry.core.errors import ErrorCode
from tests.integration.conftest import SignIn
from tests.integration.helpers import (
    API,
    CASES,
    FREE_PAYMENT,
    NEW_CASE,
    PAYMENTS,
    assert_error,
    open_case,
    payment_id,
)


@dataclass(frozen=True)
class Endpoint:
    method: str
    path: str
    success: int = 200
    staff_only: bool = False
    json: Any = None


ENDPOINTS = [
    Endpoint("GET", f"{API}/auth/me"),
    Endpoint("POST", f"{API}/auth/logout", 204),
    Endpoint("GET", CASES),
    Endpoint("POST", CASES, 201, staff_only=True, json=NEW_CASE),
    Endpoint("GET", f"{CASES}/<case>"),
    Endpoint("POST", f"{CASES}/<case>/start", staff_only=True),
    Endpoint("POST", f"{CASES}/<case>/payment", staff_only=True, json={"payment_id": "<payment>"}),
    Endpoint("GET", f"{CASES}/<case>/events"),
    Endpoint("GET", f"{PAYMENTS}?date=2026-12-21"),
    Endpoint("GET", f"{PAYMENTS}/<payment>"),
]
CHANGES = [endpoint for endpoint in ENDPOINTS if endpoint.method == "POST"]
STAFF_ONLY = [endpoint for endpoint in ENDPOINTS if endpoint.staff_only]


@pytest.fixture
def ids(staff: TestClient) -> dict[str, str]:
    return {"<case>": open_case(staff)["id"], "<payment>": payment_id(staff, FREE_PAYMENT)}


def call(client: TestClient, endpoint: Endpoint, ids: dict[str, str], **options: Any) -> Any:
    path, body = endpoint.path, endpoint.json
    for name, value in ids.items():
        path = path.replace(name, value)
        if body:
            body = {key: value if old == name else old for key, old in body.items()}
    return client.request(endpoint.method, path, **{"json": body, **options})


def name(endpoint: Endpoint) -> str:
    return f"{endpoint.method} {endpoint.path}"


def test_every_protected_endpoint_is_listed(visitor: TestClient) -> None:
    from refundry.core.openapi import build_schema
    from refundry.main import create_app

    protected = {
        (method.upper(), path)
        for path, methods in build_schema(create_app())["paths"].items()
        for method, operation in methods.items()
        if "security" in operation
    }
    listed = {
        (
            endpoint.method,
            endpoint.path.partition("?")[0]
            .replace("<case>", "{case_id}")
            .replace("<payment>", "{payment_id}"),
        )
        for endpoint in ENDPOINTS
    }
    assert listed == protected


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=name)
def test_who_may_call(
    endpoint: Endpoint,
    ids: dict[str, str],
    staff: TestClient,
    sign_in: SignIn,
    visitor: TestClient,
) -> None:
    assert_error(call(visitor, endpoint, ids), ErrorCode.NOT_AUTHENTICATED)
    response = call(sign_in("vikram"), endpoint, ids)
    if endpoint.staff_only:
        assert_error(response, ErrorCode.FORBIDDEN)
    else:
        assert response.status_code == endpoint.success
    assert call(staff, endpoint, ids).status_code == endpoint.success


@pytest.mark.parametrize("endpoint", CHANGES, ids=name)
def test_changes_need_this_sessions_csrf_token(
    endpoint: Endpoint, ids: dict[str, str], staff: TestClient, sign_in: SignIn
) -> None:
    others = sign_in("meera").headers["X-CSRF-Token"]
    for wrong in ("", "wrong", others):
        response = call(staff, endpoint, ids, headers={"X-CSRF-Token": wrong})
        assert_error(response, ErrorCode.CSRF_FAILED)
    del staff.headers["X-CSRF-Token"]
    assert_error(call(staff, endpoint, ids), ErrorCode.CSRF_FAILED)


@pytest.mark.parametrize("body", [b"{", b'{"a": "\xff"}', b"[" * 100_000, b"[]", b"{}", b""])
@pytest.mark.parametrize("path", [CASES, f"{CASES}/not-an-id/payment"])
def test_checks_run_before_validation(
    path: str, body: bytes, staff: TestClient, sign_in: SignIn, visitor: TestClient
) -> None:
    def post(client: TestClient, **headers: str) -> Any:
        headers["Content-Type"] = "application/json"
        return client.post(path, content=body, headers=headers)

    approver = sign_in("vikram")
    assert_error(post(visitor), ErrorCode.NOT_AUTHENTICATED)
    assert_error(post(approver, **{"X-CSRF-Token": "wrong"}), ErrorCode.CSRF_FAILED)
    assert_error(post(approver), ErrorCode.FORBIDDEN)
    assert_error(post(staff), ErrorCode.VALIDATION_FAILED)


def test_reads_check_sign_in_before_validation(visitor: TestClient) -> None:
    for path in (f"{CASES}?page=0", f"{CASES}/not-an-id", PAYMENTS, f"{PAYMENTS}/not-an-id"):
        assert_error(visitor.get(path), ErrorCode.NOT_AUTHENTICATED)
