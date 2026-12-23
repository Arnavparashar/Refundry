"""Two people changing the same thing at once, each on their own database connection."""

import asyncio
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from refundry.core.clock import india_date
from refundry.core.errors import ErrorCode
from refundry.modules.cases.schemas import CaseCreate
from refundry.modules.cases.service import CaseService, Change, linked_case_lookup
from refundry.modules.payments.service import PaymentService
from tests.clock import FakeClock
from tests.integration.conftest import SignIn
from tests.integration.helpers import (
    CASES,
    FREE_PAYMENT,
    NEW_CASE,
    assert_error,
    history,
    ok,
    open_case,
    payment_id,
)

type Racer = Callable[[Callable[[CaseService, Change], Any], Callable[[], Response]], Response]


def _wait_until_blocked(owner: Engine) -> None:
    """The statement timeout ends this if the second request never has to wait."""
    with owner.begin() as connection:
        connection.execute(text("SET LOCAL statement_timeout = '10s'"))
        connection.execute(
            text("""
                DO $$ BEGIN
                    WHILE NOT EXISTS (
                        SELECT FROM pg_locks l JOIN pg_stat_activity a USING (pid)
                        WHERE NOT l.granted AND a.datname = current_database()
                    ) LOOP PERFORM pg_stat_clear_snapshot(); END LOOP;
                END $$
            """)
        )


@pytest.fixture
def race(app: FastAPI, owner: Engine, staff: TestClient, clock: FakeClock) -> Racer:
    """Make a change, send a request while it is uncommitted, commit once the request waits."""
    with owner.connect() as connection:
        meera = connection.execute(
            text("SELECT id FROM users WHERE username = 'meera'")
        ).scalar_one()

    def run(change: Callable[[CaseService, Change], Any], request: Callable[[], Response]) -> Any:
        with ThreadPoolExecutor(1) as pool:
            with Session(app.state.engine) as db, db.begin():
                payments = PaymentService(db, linked_case_lookup(db))
                service = CaseService(db, payments, india_date(clock.now()))
                change(service, Change(meera, str(uuid4()), clock.now()))
                response = pool.submit(request)
                _wait_until_blocked(owner)
            return response.result(timeout=10)

    return run


def test_second_start_loses(race: Racer, staff: TestClient) -> None:
    case_id = open_case(staff)["id"]
    response = race(
        lambda cases, by: cases.start(UUID(case_id), by),
        lambda: staff.post(f"{CASES}/{case_id}/start"),
    )
    assert_error(response, ErrorCode.INVALID_TRANSITION)
    assert ok(staff.get(f"{CASES}/{case_id}"))["assignee"]["display_name"] == "Meera Nair"
    assert len(history(staff, case_id)) == 2


def test_second_link_of_a_payment_loses(race: Racer, staff: TestClient) -> None:
    first, second = open_case(staff), open_case(staff)
    payment = payment_id(staff, FREE_PAYMENT)
    response = race(
        lambda cases, by: cases.link_payment(UUID(first["id"]), UUID(payment), by),
        lambda: staff.post(f"{CASES}/{second['id']}/payment", json={"payment_id": payment}),
    )
    error = assert_error(response, ErrorCode.PAYMENT_ALREADY_LINKED)
    assert first["reference"] in error["message"]
    assert ok(staff.get(f"{CASES}/{second['id']}"))["payment"] is None
    assert len(history(staff, second["id"])) == 1


def test_second_case_for_a_payment_loses(race: Racer, staff: TestClient) -> None:
    body = {**NEW_CASE, "payment_reference": FREE_PAYMENT}
    response = race(
        lambda cases, by: cases.create(CaseCreate.model_validate(body), by),
        lambda: staff.post(CASES, json=body),
    )
    error = assert_error(response, ErrorCode.PAYMENT_ALREADY_LINKED)
    assert "RF-000026" in error["message"]
    assert ok(staff.get(CASES))["total"] == 26


def _together(*requests: Callable[[], Response]) -> list[Response]:
    barrier = Barrier(len(requests))

    def send(request: Callable[[], Response]) -> Response:
        barrier.wait(timeout=10)
        return request()

    with ThreadPoolExecutor(len(requests)) as pool:
        return list(pool.map(send, requests))


def test_parallel_requests_have_one_winner(staff: TestClient, sign_in: SignIn) -> None:
    meera = sign_in("meera")
    first, second = open_case(staff)["id"], open_case(staff)["id"]
    starts = _together(
        lambda: staff.post(f"{CASES}/{first}/start"), lambda: meera.post(f"{CASES}/{first}/start")
    )
    assert sorted(response.status_code for response in starts) == [200, 409]
    body = {"payment_id": payment_id(staff, FREE_PAYMENT)}
    links = _together(
        lambda: staff.post(f"{CASES}/{first}/payment", json=body),
        lambda: meera.post(f"{CASES}/{second}/payment", json=body),
    )
    assert sorted(response.status_code for response in links) == [200, 409]


def test_a_burst_of_requests_all_succeed(app: FastAPI, staff: TestClient) -> None:
    cookie = {"Cookie": f"refundry_session={staff.cookies['refundry_session']}"}

    async def burst() -> list[int]:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="https://testserver", headers=cookie
        ) as client:
            replies = await asyncio.gather(*(client.get("/api/v1/cases") for _ in range(120)))
        return [reply.status_code for reply in replies]

    assert asyncio.run(burst()) == [200] * 120
