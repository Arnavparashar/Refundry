"""What a failed payment is owed, from docs/RULES.md. Pure: no database, no clock."""

import datetime as dt
from dataclasses import dataclass

from refundry.modules.payments.schemas import PaymentType

# T + 1 for a payment to a person, T + 5 for a payment to a merchant.
DAYS_ALLOWED = {PaymentType.PERSON: 1, PaymentType.MERCHANT: 5}
COMPENSATION_PER_DAY_PAISE = 100_00


@dataclass(frozen=True, kw_only=True)
class PaymentFacts:
    """Taken from the payment record, never from the complaint. Dates are India calendar dates."""

    payment_type: PaymentType
    amount_paise: int
    paid_on: dt.date
    debited: bool
    credited: bool
    reversed_on: dt.date | None


@dataclass(frozen=True, kw_only=True)
class Assessment:
    refund_paise: int
    """Zero when the payment has already reversed."""
    reversal_due_by: dt.date
    days_late: int
    compensation_paise: int
    calculated_for: dt.date
    """The reversal date, or the date asked about if the payment has not reversed."""


class RulesError(Exception):
    """The rules cannot answer for this payment."""


class NotAFailedPaymentError(RulesError):
    """The payer was never debited, or the receiver was credited."""


class InconsistentPaymentError(RulesError):
    """The record contradicts itself, such as a reversal dated before the payment."""


def assess(payment: PaymentFacts, on: dt.date) -> Assessment:
    """Work out what is owed if the refund is made on `on`."""
    if payment.reversed_on is not None:
        if not payment.debited or payment.credited:
            raise InconsistentPaymentError("Reversed without being debited and uncredited.")
        if not payment.paid_on <= payment.reversed_on <= on:
            raise InconsistentPaymentError("Reversed before it was paid, or in the future.")
    if not payment.debited or payment.credited:
        raise NotAFailedPaymentError
    if on < payment.paid_on:
        raise InconsistentPaymentError("Paid in the future.")

    due_by = payment.paid_on + dt.timedelta(days=DAYS_ALLOWED[payment.payment_type])
    calculated_for = payment.reversed_on or on
    days_late = max(0, (calculated_for - due_by).days)
    return Assessment(
        refund_paise=0 if payment.reversed_on else payment.amount_paise,
        reversal_due_by=due_by,
        days_late=days_late,
        compensation_paise=days_late * COMPENSATION_PER_DAY_PAISE,
        calculated_for=calculated_for,
    )
