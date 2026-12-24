from collections.abc import Collection, Mapping, Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, case, func, or_, select
from sqlalchemy.orm import Session

from refundry.core.schemas import SortOrder
from refundry.modules.cases.models import Case, case_numbers
from refundry.modules.cases.schemas import CaseGroup, CaseListQuery, CaseSort, CaseStatus
from refundry.modules.payments import conditions
from refundry.modules.payments.schemas import PaymentType

_SORTS: Mapping[CaseSort, ColumnElement[Any]] = {
    CaseSort.CREATED_AT: Case.created_at.expression,
    CaseSort.REFERENCE: Case.reference.expression,
    CaseSort.CUSTOMER_NAME: func.lower(Case.customer_name),
    # In the order a case moves through them, not alphabetically.
    CaseSort.STATUS: case(
        {status.value: place for place, status in enumerate(CaseStatus)}, value=Case.status
    ),
}


def next_reference(db: Session) -> str:
    return f"RF-{db.execute(select(case_numbers.next_value())).scalar_one():06d}"


def by_id(db: Session, case_id: UUID) -> Case | None:
    return db.get(Case, case_id)


def lock(db: Session, case_id: UUID) -> Case | None:
    """Read the case and hold its row until the transaction ends."""
    return db.get(Case, case_id, with_for_update=True, populate_existing=True)


def linked_to(db: Session, payment_ids: Collection[UUID]) -> Sequence[Case]:
    return db.scalars(select(Case).where(Case.payment_id.in_(payment_ids))).all()


def _owed() -> ColumnElement[bool]:
    return conditions.failed(Case.payment_id, reversed_=False)


def _groups(
    late_if_paid_before: Mapping[PaymentType, datetime],
) -> Mapping[CaseGroup, ColumnElement[bool]]:
    late = conditions.paid_before(Case.payment_id, late_if_paid_before)
    return {
        CaseGroup.LATE: _owed() & late,
        CaseGroup.ON_TIME: _owed() & ~late,
        CaseGroup.NO_PAYMENT: Case.payment_id.is_(None),
        CaseGroup.RETURNED: conditions.failed(Case.payment_id, reversed_=True),
    }


def search(
    db: Session, query: CaseListQuery, late_if_paid_before: Mapping[PaymentType, datetime]
) -> tuple[Sequence[Case], int, Mapping[CaseGroup, int]]:
    """A page of cases, then how many match the search and status: in all, and in each group."""
    filters: list[ColumnElement[bool]] = []
    if query.q is not None:
        filters.append(
            or_(
                Case.reference.icontains(query.q, autoescape=True),
                Case.customer_name.icontains(query.q, autoescape=True),
                Case.reported_payment_reference.icontains(query.q, autoescape=True),
            )
        )
    if query.status:
        filters.append(Case.status.in_([status.value for status in query.status]))

    groups = _groups(late_if_paid_before)
    total, *counts = db.execute(
        select(func.count(), *(func.count().filter(group) for group in groups.values()))
        .select_from(Case)
        .where(*filters)
    ).one()

    if query.sort is CaseSort.DEADLINE:
        column: ColumnElement[Any] = case(
            (_owed(), conditions.time_left(Case.payment_id, late_if_paid_before))
        )
    else:
        column = _SORTS[query.sort]
    order = (
        (column.asc().nulls_last(), Case.id.asc())
        if query.order is SortOrder.ASC
        else (column.desc().nulls_last(), Case.id.desc())
    )
    rows = db.scalars(
        select(Case)
        .where(*filters, *([groups[query.group]] if query.group else []))
        .order_by(*order)
        .limit(query.page_size)
        .offset((query.page - 1) * query.page_size)
    ).all()
    return rows, total, dict(zip(groups, counts, strict=True))
