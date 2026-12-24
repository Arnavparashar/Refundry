"""Applies the rules to a payment record."""

import datetime as dt
from collections.abc import Mapping

from refundry.core.clock import india_date, india_day_bounds
from refundry.modules.payments.schemas import (
    EventOutcome,
    PaymentDetail,
    PaymentEventKind,
    PaymentType,
)
from refundry.modules.rules.engine import (
    COMPENSATION_PER_DAY_PAISE,
    DAYS_ALLOWED,
    InconsistentPaymentError,
    NotAFailedPaymentError,
    PaymentFacts,
    assess,
)
from refundry.modules.rules.schemas import RefundAnswer, RefundCalculation, RefundOutcome


def _facts(payment: PaymentDetail) -> PaymentFacts:
    done = {
        event.kind: event for event in payment.events if event.outcome is EventOutcome.SUCCEEDED
    }
    if any(event.amount_paise != payment.amount_paise for event in done.values()):
        raise InconsistentPaymentError("An event moved a different amount.")
    reversal = done.get(PaymentEventKind.REVERSAL)
    return PaymentFacts(
        payment_type=payment.payment_type,
        amount_paise=payment.amount_paise,
        paid_on=india_date(payment.paid_at),
        debited=PaymentEventKind.DEBIT in done,
        credited=PaymentEventKind.CREDIT in done,
        reversed_on=india_date(reversal.occurred_at) if reversal else None,
    )


def late_if_paid_before(on: dt.date) -> Mapping[PaymentType, dt.datetime]:
    """An unreversed payment is late on `on` if it was made before the time for its type."""
    return {
        type_: india_day_bounds(on - dt.timedelta(days=days))[0]
        for type_, days in DAYS_ALLOWED.items()
    }


def refund_for(payment: PaymentDetail, on: dt.date) -> RefundAnswer:
    """What the payment is owed if it is refunded on `on`, a date in India."""
    try:
        facts = _facts(payment)
        result = assess(facts, on)
    except NotAFailedPaymentError:
        return RefundAnswer(outcome=RefundOutcome.NOT_FAILED, calculation=None)
    except InconsistentPaymentError:
        return RefundAnswer(outcome=RefundOutcome.INCONSISTENT, calculation=None)
    return RefundAnswer(
        outcome=RefundOutcome.REVERSED if facts.reversed_on else RefundOutcome.DUE,
        calculation=RefundCalculation(
            refund_paise=result.refund_paise,
            compensation_paise=result.compensation_paise,
            total_paise=result.refund_paise + result.compensation_paise,
            reversal_due_by=result.reversal_due_by,
            days_allowed=DAYS_ALLOWED[facts.payment_type],
            days_late=result.days_late,
            compensation_per_day_paise=COMPENSATION_PER_DAY_PAISE,
            calculated_for=result.calculated_for,
        ),
    )
