"""Types for working out what a failed payment is owed. Nothing here calculates yet."""

import datetime as dt
from dataclasses import dataclass
from typing import Protocol

from refundry.modules.payments.schemas import PaymentType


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
    rule: str
    """Which rule applied, so staff can check it against docs/RULES.md."""


class RulesError(Exception):
    """The rules cannot answer for this payment."""


class NotAFailedPaymentError(RulesError):
    """The payer was never debited, or the receiver was credited."""


class InconsistentPaymentError(RulesError):
    """The record contradicts itself, such as a reversal dated before the payment."""


class RefundRules(Protocol):
    def assess(self, payment: PaymentFacts, on: dt.date) -> Assessment:
        """Work out what is owed if the refund is made on `on`.

        Pure: the same input always gives the same answer. Raises NotAFailedPaymentError or
        InconsistentPaymentError.
        """
        ...
