from collections import Counter
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text
from sqlalchemy.orm import Session

from refundry.core.errors import ErrorCode
from refundry.modules.audit import service as audit
from tests.clock import FakeClock
from tests.integration.conftest import SignIn
from tests.integration.helpers import (
    CASES,
    FREE_PAYMENT,
    NEW_CASE,
    OTHER_FREE_PAYMENT,
    PAYMENTS,
    SHOP_PAYMENT,
    UNKNOWN_ID,
    assert_error,
    history,
    ok,
    open_case,
    payment_id,
)


def listed(client: TestClient, **params: Any) -> list[str]:
    return [item["reference"] for item in ok(client.get(CASES, params=params))["items"]]


def test_create_without_a_payment(staff: TestClient) -> None:
    case = open_case(staff)
    assert case["reference"] == "RF-000026"
    assert (case["status"], case["payment"], case["assignee"]) == ("NEW", None, None)
    assert case["created_by"]["display_name"] == "Asha Rao"
    assert case["created_at"] == case["updated_at"] == "2026-12-22T06:30:00Z"
    assert ok(staff.get(f"{CASES}/{case['id']}")) == case
    [created] = history(staff, case["id"])
    assert (created["kind"], created["details"]) == (
        "CASE_CREATED",
        {"reported_payment_reference": None},
    )


def test_create_links_a_matching_payment(staff: TestClient) -> None:
    response = staff.post(CASES, json={**NEW_CASE, "payment_reference": FREE_PAYMENT})
    case = ok(response, 201)
    assert case["payment"]["reference"] == FREE_PAYMENT
    assert case["payment"]["linked_case"] == {"id": case["id"], "reference": case["reference"]}
    created, linked = history(staff, case["id"])
    assert created["kind"] == "CASE_CREATED"
    assert linked["kind"] == "PAYMENT_LINKED"
    assert linked["details"] == {
        "payment_reference": FREE_PAYMENT,
        "previous_payment_reference": None,
    }
    assert created["request_id"] == linked["request_id"] == response.headers["X-Request-ID"]
    assert linked["actor"]["display_name"] == "Asha Rao"


def test_create_keeps_a_reference_that_matches_nothing(staff: TestClient) -> None:
    case = open_case(staff, "600000000099")
    assert (case["payment"], case["reported_payment_reference"]) == (None, "600000000099")
    assert len(history(staff, case["id"])) == 1


def test_create_names_the_case_that_has_the_payment(staff: TestClient) -> None:
    response = staff.post(CASES, json={**NEW_CASE, "payment_reference": SHOP_PAYMENT})
    error = assert_error(response, ErrorCode.PAYMENT_ALREADY_LINKED)
    assert error["message"] == "That payment is already linked to case RF-000022."
    assert ok(staff.get(CASES))["total"] == 25


def test_start(staff: TestClient, sign_in: SignIn) -> None:
    case = open_case(staff)
    started = ok(sign_in("meera").post(f"{CASES}/{case['id']}/start"))
    assert started["status"] == "INVESTIGATING"
    assert started["assignee"]["display_name"] == "Meera Nair"
    error = assert_error(staff.post(f"{CASES}/{case['id']}/start"), ErrorCode.INVALID_TRANSITION)
    assert error["message"] == "This case is already marked investigating."
    assert [item["kind"] for item in history(staff, case["id"])] == [
        "CASE_CREATED",
        "INVESTIGATION_STARTED",
    ]


def test_link_replace_and_repeat(staff: TestClient) -> None:
    case = open_case(staff)
    path = f"{CASES}/{case['id']}/payment"
    first, second = payment_id(staff, FREE_PAYMENT), payment_id(staff, OTHER_FREE_PAYMENT)
    assert ok(staff.post(path, json={"payment_id": first}))["payment"]["id"] == first
    ok(staff.post(f"{CASES}/{case['id']}/start"))
    replaced = ok(staff.post(path, json={"payment_id": second}))
    assert replaced["payment"]["id"] == second
    assert ok(staff.post(path, json={"payment_id": second})) == replaced

    events = history(staff, case["id"])
    assert [item["kind"] for item in events] == [
        "CASE_CREATED",
        "PAYMENT_LINKED",
        "INVESTIGATION_STARTED",
        "PAYMENT_LINKED",
    ]
    assert events[-1]["details"] == {
        "payment_reference": OTHER_FREE_PAYMENT,
        "previous_payment_reference": FREE_PAYMENT,
    }
    # The replaced payment is free again.
    assert ok(staff.get(f"{PAYMENTS}/{first}"))["linked_case"] is None


def test_link_refusals(staff: TestClient, owner: Engine) -> None:
    case = open_case(staff)
    path = f"{CASES}/{case['id']}/payment"
    taken = {"payment_id": payment_id(staff, SHOP_PAYMENT)}
    error = assert_error(staff.post(path, json=taken), ErrorCode.PAYMENT_ALREADY_LINKED)
    assert "RF-000022" in error["message"]
    unknown = {"payment_id": str(UNKNOWN_ID)}
    assert_error(staff.post(path, json=unknown), ErrorCode.PAYMENT_NOT_FOUND)
    with owner.begin() as connection:
        connection.execute(
            text("UPDATE cases SET status = 'CLOSED' WHERE id = :id"), {"id": case["id"]}
        )
    free = {"payment_id": payment_id(staff, FREE_PAYMENT)}
    assert_error(staff.post(path, json=free), ErrorCode.INVALID_TRANSITION)
    assert len(history(staff, case["id"])) == 1


def test_unknown_case(staff: TestClient) -> None:
    path = f"{CASES}/{UNKNOWN_ID}"
    body = {"payment_id": payment_id(staff, FREE_PAYMENT)}
    for response in (
        staff.get(path),
        staff.get(f"{path}/events"),
        staff.post(f"{path}/start"),
        staff.post(f"{path}/payment", json=body),
    ):
        assert_error(response, ErrorCode.CASE_NOT_FOUND)


def test_list_pages_and_sorting(staff: TestClient) -> None:
    first = ok(staff.get(CASES, params={"page_size": 10}))
    assert (first["page"], first["page_size"], first["total"]) == (1, 10, 25)
    assert first["items"][0]["reference"] == "RF-000025"
    pages = [
        reference
        for page in (1, 2, 3, 4)
        for reference in listed(staff, page=page, page_size=10, sort="status")
    ]
    assert len(pages) == len(set(pages)) == 25

    by_reference = listed(staff, sort="reference", order="asc")
    assert by_reference == sorted(by_reference)
    names = [
        item["customer_name"]
        for item in ok(staff.get(CASES, params={"sort": "customer_name", "order": "asc"}))["items"]
    ]
    assert names == sorted(names, key=str.lower)
    statuses = [
        item["status"]
        for item in ok(staff.get(CASES, params={"sort": "status", "order": "asc"}))["items"]
    ]
    assert statuses == sorted(statuses, key=["NEW", "INVESTIGATING"].index)


def test_list_search_and_status(staff: TestClient) -> None:
    assert listed(staff, q="rf-000022") == ["RF-000022"]
    assert listed(staff, q=SHOP_PAYMENT) == ["RF-000022"]
    assert set(listed(staff, q="ROHAN")) == {"RF-000011", "RF-000022"}
    new, started = listed(staff, status="NEW"), listed(staff, status="INVESTIGATING")
    assert new
    assert started
    assert len(listed(staff, status=["NEW", "INVESTIGATING"])) == len(new) + len(started) == 25
    assert listed(staff, status="CLOSED") == []


@pytest.mark.parametrize("wildcard", ["%", "_", "\\", "/"])
def test_search_has_no_wildcards(staff: TestClient, wildcard: str) -> None:
    assert listed(staff, q=wildcard) == []
    body = {**NEW_CASE, "customer_name": f"A{wildcard}B"}
    case = ok(staff.post(CASES, json=body), 201)
    assert listed(staff, q=wildcard) == [case["reference"]]


def test_list_uses_a_fixed_number_of_queries(staff: TestClient, app: FastAPI) -> None:
    statements: list[str] = []

    @event.listens_for(app.state.engine, "before_cursor_execute")
    def count(*args: Any) -> None:
        statements.append(args[2])

    def queries(page_size: int) -> int:
        statements.clear()
        ok(staff.get(CASES, params={"page_size": page_size, "status": "INVESTIGATING"}))
        return len(statements)

    assert queries(3) == queries(25) <= 7


def _group_of(item: dict[str, Any]) -> str | None:
    if item["refund"] is None:
        return "NO_PAYMENT"
    if item["refund"]["outcome"] == "REVERSED":
        return "RETURNED"
    if item["refund"]["outcome"] != "DUE":
        return None
    return "LATE" if item["refund"]["calculation"]["days_late"] else "ON_TIME"


@pytest.mark.parametrize("days", [0, 1, 4, 5, 30])
def test_groups_agree_with_the_rules(sign_in: SignIn, clock: FakeClock, days: int) -> None:
    clock.advance(days=days)
    staff = sign_in("asha")
    everything = ok(staff.get(CASES))
    expected = Counter(_group_of(item) for item in everything["items"])
    counts = everything["groups"]
    assert counts["all"] == 25
    for group in ("LATE", "ON_TIME", "NO_PAYMENT", "RETURNED"):
        found = ok(staff.get(CASES, params={"group": group}))
        assert {_group_of(item) for item in found["items"]} <= {group}
        assert found["total"] == len(found["items"]) == expected[group] == counts[group.lower()]
        assert found["groups"] == counts


def test_group_counts_follow_the_search_and_status(staff: TestClient) -> None:
    found = ok(staff.get(CASES, params={"q": "rohan", "status": "NEW", "group": "LATE"}))
    assert found["items"] == []
    assert (found["total"], found["groups"]["all"], found["groups"]["on_time"]) == (0, 1, 1)


def test_a_paid_or_contradictory_payment_is_in_no_group(staff: TestClient, owner: Engine) -> None:
    credited = open_case(staff, "635012340021")
    contradictory = open_case(staff, FREE_PAYMENT)
    with owner.begin() as connection:
        connection.execute(
            text(
                "UPDATE payment_events SET amount_paise = 1 WHERE kind = 'DEBIT' AND payment_id = "
                "(SELECT id FROM payments WHERE reference = :reference)"
            ),
            {"reference": FREE_PAYMENT},
        )
    found = ok(staff.get(CASES, params={"q": NEW_CASE["customer_name"]}))
    assert {item["reference"]: item["refund"]["outcome"] for item in found["items"]} == {
        credited["reference"]: "NOT_FAILED",
        contradictory["reference"]: "INCONSISTENT",
    }
    assert found["groups"] == {
        "all": 2, "late": 0, "on_time": 0, "no_payment": 0, "returned": 0
    }  # fmt: skip


@pytest.mark.parametrize("order", ["asc", "desc"])
def test_sorting_by_deadline_keeps_what_is_not_owed_last(staff: TestClient, order: str) -> None:
    items = ok(staff.get(CASES, params={"sort": "deadline", "order": order}))["items"]
    due = [
        item["refund"]["calculation"]["reversal_due_by"]
        for item in items
        if _group_of(item) in ("LATE", "ON_TIME")
    ]
    assert due == sorted(due, reverse=order == "desc")
    assert all(_group_of(item) in ("LATE", "ON_TIME") for item in items[: len(due)])


def _nothing_changed(client: TestClient, case_id: str) -> None:
    assert ok(client.get(f"{CASES}/{case_id}"))["status"] == "NEW"
    assert [item["kind"] for item in history(client, case_id)] == ["CASE_CREATED"]


def test_no_change_without_its_history(staff: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    case = open_case(staff)

    def fail(*args: Any, **options: Any) -> None:
        raise RuntimeError

    with monkeypatch.context() as patch:
        patch.setattr(audit, "record", fail)
        assert_error(staff.post(f"{CASES}/{case['id']}/start"), ErrorCode.INTERNAL_ERROR)
    _nothing_changed(staff, case["id"])


def test_failed_commit_is_an_error_and_leaves_no_history(staff: TestClient, app: FastAPI) -> None:
    case = open_case(staff)

    def fail(db: Session) -> None:
        # By now the change and its history row have both been sent to the database.
        kinds = db.scalars(
            text("SELECT kind FROM case_events WHERE case_id = :id"), {"id": case["id"]}
        ).all()
        assert "INVESTIGATION_STARTED" in kinds
        raise RuntimeError

    event.listen(app.state.sessions, "before_commit", fail)
    try:
        response = staff.post(f"{CASES}/{case['id']}/start")
    finally:
        event.remove(app.state.sessions, "before_commit", fail)
    assert_error(response, ErrorCode.INTERNAL_ERROR)
    _nothing_changed(staff, case["id"])


@pytest.mark.parametrize(
    ("payment", "outcome", "refund", "compensation"),
    [
        ("635512340001", "DUE", 2_400_00, 0),
        ("634612340011", "DUE", 125_000_00, 900_00),
        ("634212340008", "REVERSED", 0, 300_00),
        ("633912340009", "REVERSED", 0, 400_00),
    ],
)
def test_a_case_shows_what_its_payment_is_owed(
    staff: TestClient, payment: str, outcome: str, refund: int, compensation: int
) -> None:
    found = ok(staff.get(CASES, params={"q": payment}))["items"][0]
    answer = ok(staff.get(f"{CASES}/{found['id']}"))["refund"]
    assert answer["outcome"] == outcome
    assert answer["calculation"]["refund_paise"] == refund
    assert answer["calculation"]["compensation_paise"] == compensation


def test_what_is_owed_follows_the_date_in_india(sign_in: SignIn, clock: FakeClock) -> None:
    # Due by 26 December. India reaches the 27th at 18:30 UTC on the 26th.
    clock.advance(days=4, hours=11, minutes=59)
    staff = sign_in("asha")

    def compensation() -> Any:
        case_id = ok(staff.get(CASES, params={"q": SHOP_PAYMENT}))["items"][0]["id"]
        return ok(staff.get(f"{CASES}/{case_id}"))["refund"]["calculation"]["compensation_paise"]

    assert compensation() == 0
    clock.advance(minutes=1)
    assert compensation() == 100_00


def test_a_case_without_a_payment_has_no_refund(staff: TestClient) -> None:
    found = ok(staff.get(CASES, params={"q": "600000000001"}))["items"][0]
    assert ok(staff.get(f"{CASES}/{found['id']}"))["refund"] is None
