from collections.abc import Collection, Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from refundry.modules.payments.models import Payment, PaymentEventRow


def by_id(db: Session, payment_id: UUID) -> Payment | None:
    return db.get(Payment, payment_id)


def by_ids(db: Session, ids: Collection[UUID]) -> Sequence[Payment]:
    return db.scalars(select(Payment).where(Payment.id.in_(ids))).all()


def by_reference(db: Session, reference: str) -> Payment | None:
    return db.scalar(select(Payment).where(Payment.reference == reference))


def search(
    db: Session,
    *,
    reference: str | None,
    amount_paise: int | None,
    paid_between: tuple[datetime, datetime] | None,
    limit: int,
    offset: int,
) -> tuple[Sequence[Payment], int]:
    filters: list[ColumnElement[bool]] = []
    if reference is not None:
        filters.append(Payment.reference == reference)
    if amount_paise is not None:
        filters.append(Payment.amount_paise == amount_paise)
    if paid_between is not None:
        start, end = paid_between
        filters += [Payment.paid_at >= start, Payment.paid_at < end]
    total = db.scalar(select(func.count()).select_from(Payment).where(*filters)) or 0
    rows = db.scalars(
        select(Payment)
        .where(*filters)
        .order_by(Payment.paid_at.desc(), Payment.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return rows, total


def events(db: Session, payment_ids: Collection[UUID]) -> Sequence[PaymentEventRow]:
    return db.scalars(
        select(PaymentEventRow)
        .where(PaymentEventRow.payment_id.in_(payment_ids))
        .order_by(PaymentEventRow.occurred_at, PaymentEventRow.id)
    ).all()
