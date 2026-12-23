"""The worked examples in docs/RULES.md, and the records the rules must refuse."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from refundry.modules.payments.schemas import (
    EventOutcome,
    PaymentDetail,
    PaymentEvent,
    PaymentEventKind,
    PaymentType,
)
from refundry.modules.rules.schemas import RefundCalculation, RefundOutcome
from refundry.modules.rules.service import refund_for

AMOUNT = 2_400_00
MONDAY_NOON = datetime(2026, 12, 21, 6, 30, tzinfo=UTC)
MERCHANT, PERSON = PaymentType.MERCHANT, PaymentType.PERSON
DEBIT, CREDIT, REVERSAL = PaymentEventKind
YEAR_END = date(2026, 12, 31)


def event(
    kind: PaymentEventKind,
    at: datetime = MONDAY_NOON,
    outcome: EventOutcome = EventOutcome.SUCCEEDED,
    amount: int = AMOUNT,
) -> PaymentEvent:
    return PaymentEvent(id=uuid4(), kind=kind, outcome=outcome, amount_paise=amount, occurred_at=at)


def payment(
    *events: PaymentEvent, kind: PaymentType = MERCHANT, paid_at: datetime = MONDAY_NOON
) -> PaymentDetail:
    return PaymentDetail(
        id=uuid4(),
        reference="635512340001",
        amount_paise=AMOUNT,
        payment_type=kind,
        payer_name="Payer",
        payer_upi_id_masked="pa***@simbank",
        payee_name="Payee",
        payee_upi_id_masked="pa***@simbank",
        paid_at=paid_at,
        linked_case=None,
        events=list(events),
    )


def noon(day: int) -> datetime:
    return datetime(2026, 12, day, 6, 30, tzinfo=UTC)


def calculate(item: PaymentDetail, on: date) -> RefundCalculation:
    calculation = refund_for(item, on).calculation
    assert calculation is not None
    return calculation


EXAMPLES = [
    (MERCHANT, 26, 0, 0),
    (MERCHANT, 27, 1, 100_00),
    (MERCHANT, 30, 4, 400_00),
    (PERSON, 22, 0, 0),
    (PERSON, 23, 1, 100_00),
    (PERSON, 30, 8, 800_00),
]


@pytest.mark.parametrize(("kind", "day", "late", "compensation"), EXAMPLES)
def test_reversed_payment(kind: PaymentType, day: int, late: int, compensation: int) -> None:
    item = payment(event(DEBIT), event(REVERSAL, noon(day)), kind=kind)
    assert refund_for(item, YEAR_END).outcome is RefundOutcome.REVERSED
    result = calculate(item, YEAR_END)
    assert (result.days_late, result.compensation_paise) == (late, compensation)
    assert (result.refund_paise, result.total_paise) == (0, compensation)
    assert result.calculated_for == date(2026, 12, day)


@pytest.mark.parametrize(("kind", "day", "late", "compensation"), EXAMPLES)
def test_payment_still_owed(kind: PaymentType, day: int, late: int, compensation: int) -> None:
    item = payment(event(DEBIT), event(CREDIT, outcome=EventOutcome.FAILED), kind=kind)
    on = date(2026, 12, day)
    assert refund_for(item, on).outcome is RefundOutcome.DUE
    result = calculate(item, on)
    assert (result.days_late, result.compensation_paise) == (late, compensation)
    assert (result.refund_paise, result.total_paise) == (AMOUNT, AMOUNT + compensation)
    assert result.reversal_due_by == date(2026, 12, 26 if kind is MERCHANT else 22)


def test_a_failed_reversal_is_still_owed() -> None:
    item = payment(event(DEBIT), event(REVERSAL, noon(23), EventOutcome.FAILED))
    assert refund_for(item, YEAR_END).outcome is RefundOutcome.DUE


def test_payment_just_after_midnight_belongs_to_the_india_date() -> None:
    paid_at = datetime(2026, 12, 20, 19, 0, tzinfo=UTC)
    item = payment(event(DEBIT, paid_at), kind=PERSON, paid_at=paid_at)
    assert calculate(item, date(2026, 12, 22)).days_late == 0


def test_reversal_just_after_midnight_belongs_to_the_india_date() -> None:
    item = payment(
        event(DEBIT), event(REVERSAL, datetime(2026, 12, 22, 18, 30, tzinfo=UTC)), kind=PERSON
    )
    assert calculate(item, YEAR_END).days_late == 1


def test_days_are_counted_across_a_year_and_a_leap_day() -> None:
    paid_at = datetime(2027, 12, 31, 6, 30, tzinfo=UTC)
    item = payment(event(DEBIT, paid_at), kind=PERSON, paid_at=paid_at)
    result = calculate(item, date(2028, 3, 1))
    assert result.reversal_due_by == date(2028, 1, 1)
    assert result.days_late == 60


@pytest.mark.parametrize(
    "events",
    [[], [event(DEBIT, outcome=EventOutcome.FAILED)], [event(DEBIT), event(CREDIT)]],
    ids=["no events", "debit failed", "credited"],
)
def test_no_amount_when_the_payment_did_not_fail(events: list[PaymentEvent]) -> None:
    answer = refund_for(payment(*events), YEAR_END)
    assert (answer.outcome, answer.calculation) == (RefundOutcome.NOT_FAILED, None)


@pytest.mark.parametrize(
    ("events", "on"),
    [
        ([event(DEBIT), event(REVERSAL, noon(20))], YEAR_END),
        ([event(DEBIT), event(REVERSAL, noon(23))], date(2026, 12, 22)),
        ([event(REVERSAL, noon(23))], YEAR_END),
        ([event(DEBIT), event(CREDIT), event(REVERSAL, noon(23))], YEAR_END),
        ([event(DEBIT), event(REVERSAL, noon(23), amount=AMOUNT - 1)], YEAR_END),
        ([event(DEBIT)], date(2026, 12, 20)),
    ],
    ids=[
        "reversed before payment",
        "reversed in the future",
        "never debited",
        "credited and reversed",
        "partly reversed",
        "paid in the future",
    ],
)
def test_no_amount_when_the_record_contradicts_itself(events: list[PaymentEvent], on: date) -> None:
    answer = refund_for(payment(*events), on)
    assert (answer.outcome, answer.calculation) == (RefundOutcome.INCONSISTENT, None)
