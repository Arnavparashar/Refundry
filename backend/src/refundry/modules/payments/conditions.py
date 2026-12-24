"""Conditions on a payment, for a query on another table that holds payment ids.

They let `cases` filter and sort by its payments in one query without knowing these tables.
"""

from collections.abc import Mapping
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, and_, case, or_, select
from sqlalchemy.orm import InstrumentedAttribute

from refundry.modules.payments.models import Payment, PaymentEventRow
from refundry.modules.payments.schemas import EventOutcome, PaymentEventKind, PaymentType

type PaymentIdColumn = InstrumentedAttribute[UUID | None]


def _succeeded(payment_id: PaymentIdColumn, kind: PaymentEventKind) -> ColumnElement[bool]:
    return (
        select(PaymentEventRow.id)
        .where(
            PaymentEventRow.payment_id == payment_id,
            PaymentEventRow.kind == kind.value,
            PaymentEventRow.outcome == EventOutcome.SUCCEEDED.value,
        )
        .correlate_except(PaymentEventRow)
        .exists()
    )


def _amounts_agree(payment_id: PaymentIdColumn) -> ColumnElement[bool]:
    return ~(
        select(PaymentEventRow.id)
        .join(Payment, Payment.id == PaymentEventRow.payment_id)
        .where(
            PaymentEventRow.payment_id == payment_id,
            PaymentEventRow.outcome == EventOutcome.SUCCEEDED.value,
            PaymentEventRow.amount_paise != Payment.amount_paise,
        )
        .correlate_except(PaymentEventRow, Payment)
        .exists()
    )


def failed(payment_id: PaymentIdColumn, *, reversed_: bool) -> ColumnElement[bool]:
    """Debited and never credited, and either reversed since or not."""
    reversal = _succeeded(payment_id, PaymentEventKind.REVERSAL)
    return and_(
        _succeeded(payment_id, PaymentEventKind.DEBIT),
        ~_succeeded(payment_id, PaymentEventKind.CREDIT),
        reversal if reversed_ else ~reversal,
        _amounts_agree(payment_id),
    )


def paid_before(
    payment_id: PaymentIdColumn, times: Mapping[PaymentType, datetime]
) -> ColumnElement[bool]:
    """Paid before the time given for its type."""
    return (
        select(Payment.id)
        .where(
            Payment.id == payment_id,
            or_(
                *(
                    and_(Payment.payment_type == type_.value, Payment.paid_at < time)
                    for type_, time in times.items()
                )
            ),
        )
        .correlate_except(Payment)
        .exists()
    )


def time_left(
    payment_id: PaymentIdColumn, times: Mapping[PaymentType, datetime]
) -> ColumnElement[Any]:
    """How long after the time given for its type it was paid. Negative when before."""
    limit = case({type_.value: time for type_, time in times.items()}, value=Payment.payment_type)
    return (
        select(Payment.paid_at - limit)
        .where(Payment.id == payment_id)
        .correlate_except(Payment)
        .scalar_subquery()
    )
