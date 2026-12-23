import logging
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response

from refundry.core.errors import STATUS, ErrorCode

CASES = "/api/v1/cases"
PAYMENTS = "/api/v1/payments"
LOGIN = "/api/v1/auth/login"


def error_of(response: Response, status: int, code: ErrorCode) -> dict[str, Any]:
    assert response.status_code == status
    assert set(response.json()) == {"error"}
    error: dict[str, Any] = response.json()["error"]
    assert set(error) == {"code", "message", "request_id", "fields"}
    assert error["code"] == code
    assert error["request_id"] == response.headers["X-Request-ID"]
    UUID(error["request_id"])
    return error


def field_messages(response: Response) -> dict[str, str]:
    error = error_of(response, 422, ErrorCode.VALIDATION_FAILED)
    return {item["field"]: item["message"] for item in error["fields"]}


def test_every_code_has_a_status() -> None:
    assert set(STATUS) == set(ErrorCode)


def test_unknown_path(client: TestClient) -> None:
    error_of(client.get("/api/v1/nothing"), 404, ErrorCode.NOT_FOUND)
    error_of(client.get(f"{CASES}/"), 404, ErrorCode.NOT_FOUND)


def test_wrong_method(client: TestClient) -> None:
    response = client.delete(PAYMENTS)
    error_of(response, 405, ErrorCode.METHOD_NOT_ALLOWED)
    assert response.headers["Allow"] == "GET"


def test_unhandled_exception_hides_its_text(
    app: FastAPI, client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    submitted = "s3cret"

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError(submitted)

    with caplog.at_level(logging.ERROR):
        response = client.get("/boom")
    error = error_of(response, 500, ErrorCode.INTERNAL_ERROR)
    assert submitted not in response.text
    assert submitted not in caplog.text
    assert error["request_id"] in caplog.text


def test_request_id_comes_from_the_server(client: TestClient) -> None:
    first = client.get("/health/live", headers={"X-Request-ID": "mine"})
    second = client.get("/health/live")
    assert first.json() == {"status": "ok"}
    assert first.headers["X-Request-ID"] not in {"mine", second.headers["X-Request-ID"]}


@pytest.mark.parametrize(
    "body",
    [
        {"username": "asha", "password": ["hunter2"]},
        {"username": "asha", "password": "hunter2" * 100},
        {"username": "asha", "password": "ok", "hunter2": "hunter2"},
        {"username": {"hunter2": "hunter2"}},
        "hunter2",
    ],
)
def test_validation_never_repeats_input(client: TestClient, body: object) -> None:
    response = client.post(LOGIN, json=body)
    error_of(response, 422, ErrorCode.VALIDATION_FAILED)
    assert "hunter2" not in response.text


@pytest.mark.parametrize("content", [b"", b"{hunter2", b'{"a": "\xff"}', b"null"])
def test_unreadable_body(client: TestClient, content: bytes) -> None:
    response = client.post(LOGIN, content=content, headers={"Content-Type": "application/json"})
    assert error_of(response, 422, ErrorCode.VALIDATION_FAILED)["fields"] == []
    assert "hunter2" not in response.text


def test_case_create_messages(client: TestClient) -> None:
    body = {"customer_name": " A ", "complaint": " short   ", "payment_reference": "12a"}
    assert field_messages(client.post(CASES, json=body)) == {
        "customer_name": "Enter at least 2 characters.",
        "complaint": "Enter at least 10 characters.",
        "payment_reference": "Enter the 12-digit payment reference.",
    }
    assert field_messages(client.post(CASES, json={"complaint": "a\x00" * 10})) == {
        "customer_name": "This is required.",
        "complaint": "Remove the unsupported characters.",
    }


def test_bad_ids_and_filters(client: TestClient) -> None:
    long_search = client.get(CASES, params={"q": "a" * 121})
    assert field_messages(long_search) == {"q": "Enter no more than 120 characters."}
    assert field_messages(client.get(f"{CASES}/nope")) == {"case_id": "This ID is not valid."}
    query = "?page=0&page_size=101&sort=amount&status=OPEN"
    assert field_messages(client.get(CASES + query)) == {
        "page": "Must be at least 1.",
        "page_size": "Must be no more than 100.",
        "sort": "Choose one of: 'created_at', 'reference', 'customer_name' or 'status'.",
        "status": "Choose one of: 'NEW', 'INVESTIGATING', 'AWAITING_APPROVAL', 'APPROVED', "
        "'REFUNDED', 'REJECTED' or 'CLOSED'.",
    }


def test_payment_search_filters(client: TestClient) -> None:
    for query in ("", "?page=2", "?reference="):
        error = error_of(client.get(PAYMENTS + query), 422, ErrorCode.VALIDATION_FAILED)
        assert error["message"] == "Enter a payment reference, an amount or a date."
    query = "?amount_paise=0&date=9999-12-31&reference=1"
    assert field_messages(client.get(PAYMENTS + query)) == {
        "amount_paise": "Must be more than 0.",
        "date": "Must be no more than 2100-01-01.",
        "reference": "Enter the 12-digit payment reference.",
    }
    assert field_messages(client.get(f"{PAYMENTS}?date=21/12/2026&amount_paise=1.5")) == {
        "amount_paise": "Enter a whole number.",
        "date": "Enter a date as YYYY-MM-DD.",
    }


def test_valid_requests_reach_the_placeholders(client: TestClient) -> None:
    case = f"{CASES}/{uuid4()}"
    create = {
        "customer_name": "Asha",
        "complaint": "Money left my account",
        "payment_reference": "",
    }
    responses = [
        client.post(LOGIN, json={"username": "asha", "password": "x"}),
        client.post("/api/v1/auth/logout"),
        client.get("/api/v1/auth/me"),
        client.get(f"{CASES}?status=NEW&status=INVESTIGATING&q=asha"),
        client.post(CASES, json=create),
        client.get(case),
        client.post(f"{case}/start"),
        client.post(f"{case}/payment", json={"payment_id": str(uuid4())}),
        client.get(f"{case}/events"),
        client.get(f"{PAYMENTS}?date=2026-12-21"),
        client.get(f"{PAYMENTS}/{uuid4()}"),
        client.get("/health/ready"),
    ]
    for response in responses:
        error_of(response, 501, ErrorCode.NOT_IMPLEMENTED)
