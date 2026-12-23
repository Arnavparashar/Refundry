from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from refundry.core.config import Settings
from refundry.core.errors import ErrorCode
from refundry.main import create_app
from tests.integration.helpers import (
    MIDNIGHT_PAYMENT,
    PAYMENTS,
    SHOP_PAYMENT,
    UNKNOWN_ID,
    assert_error,
    ok,
    payment_id,
)


def found(client: TestClient, **params: str | int) -> list[str]:
    return [item["reference"] for item in ok(client.get(PAYMENTS, params=params))["items"]]


def test_search_by_india_date(staff: TestClient) -> None:
    monday = found(staff, date="2026-12-21")
    assert monday == [
        "635512340020",
        SHOP_PAYMENT,
        "635512340023",
        # Paid at 00:30 in India, which is 20 December in UTC.
        MIDNIGHT_PAYMENT,
    ]
    assert MIDNIGHT_PAYMENT not in found(staff, date="2026-12-20")


def test_filters_combine(staff: TestClient) -> None:
    assert found(staff, amount_paise=99900, date="2026-12-19") == ["635312340004", "635312340003"]
    assert found(staff, amount_paise=240000) == ["635612340025", SHOP_PAYMENT]
    assert found(staff, amount_paise=240000, reference=SHOP_PAYMENT) == [SHOP_PAYMENT]
    assert found(staff, amount_paise=1, reference=SHOP_PAYMENT) == []
    page = ok(staff.get(PAYMENTS, params={"amount_paise": 99900, "page": 2, "page_size": 1}))
    assert (page["total"], [item["reference"] for item in page["items"]]) == (2, ["635312340003"])


def test_detail_masks_and_names_the_case(staff: TestClient) -> None:
    response = staff.get(f"{PAYMENTS}/{payment_id(staff, SHOP_PAYMENT)}")
    payment = ok(response)
    assert payment["amount_paise"] == 240000
    assert payment["payment_type"] == "MERCHANT"
    assert payment["payer_upi_id_masked"] == "ro***@simbank"
    assert payment["payee_upi_id_masked"] == "ex***@simbank"
    assert "rohan.namuna" not in response.text
    assert payment["linked_case"]["reference"] == "RF-000022"
    assert [(item["kind"], item["outcome"]) for item in payment["events"]] == [
        ("DEBIT", "SUCCEEDED"),
        ("CREDIT", "FAILED"),
    ]


def test_unknown_payment(staff: TestClient) -> None:
    assert_error(staff.get(f"{PAYMENTS}/{UNKNOWN_ID}"), ErrorCode.PAYMENT_NOT_FOUND)


def test_ready(app: FastAPI, visitor: TestClient) -> None:
    assert ok(visitor.get("/health/ready")) == {"status": "ok"}


def test_not_ready_without_a_database() -> None:
    # Nothing listens on port 1.
    settings = Settings(db_host="127.0.0.1", db_port=1, db_app_password=SecretStr("x"))
    with TestClient(create_app(settings)) as client:
        assert_error(client.get("/health/ready"), ErrorCode.NOT_READY)
        ok(client.get("/health/live"))
