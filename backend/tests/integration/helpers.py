from typing import Any
from uuid import UUID

from fastapi.testclient import TestClient
from httpx import Response

from refundry.core.errors import STATUS, ErrorCode

API = "/api/v1"
CASES = f"{API}/cases"
PAYMENTS = f"{API}/payments"

# From the simulated data.
SHOP_PAYMENT = "635512340001"
MIDNIGHT_PAYMENT = "635512340002"
FREE_PAYMENT = "635512340023"
OTHER_FREE_PAYMENT = "635612340025"
UNKNOWN_ID = UUID(int=0)
NEW_CASE = {"customer_name": "Asha Test", "complaint": "Money left my account."}


def assert_error(response: Response, code: ErrorCode) -> dict[str, Any]:
    error: dict[str, Any] = response.json()["error"]
    assert (response.status_code, error["code"]) == (STATUS[code], code)
    assert error["request_id"] == response.headers["X-Request-ID"]
    return error


def ok(response: Response, status: int = 200) -> dict[str, Any]:
    assert response.status_code == status, response.text
    body: dict[str, Any] = response.json()
    return body


def payment_id(client: TestClient, reference: str) -> str:
    [payment] = ok(client.get(PAYMENTS, params={"reference": reference}))["items"]
    return str(payment["id"])


def open_case(client: TestClient, reference: str | None = None) -> dict[str, Any]:
    return ok(client.post(CASES, json={**NEW_CASE, "payment_reference": reference}), 201)


def history(client: TestClient, case_id: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = ok(client.get(f"{CASES}/{case_id}/events"))["items"]
    return items
