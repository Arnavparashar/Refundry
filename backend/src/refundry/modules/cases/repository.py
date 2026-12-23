from collections.abc import Collection, Mapping, Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, case, func, or_, select
from sqlalchemy.orm import Session

from refundry.core.schemas import SortOrder
from refundry.modules.cases.models import Case, case_numbers
from refundry.modules.cases.schemas import CaseListQuery, CaseSort, CaseStatus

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


def search(db: Session, query: CaseListQuery) -> tuple[Sequence[Case], int]:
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

    column = _SORTS[query.sort]
    order = (
        (column.asc(), Case.id.asc())
        if query.order is SortOrder.ASC
        else (column.desc(), Case.id.desc())
    )
    total = db.scalar(select(func.count()).select_from(Case).where(*filters)) or 0
    rows = db.scalars(
        select(Case)
        .where(*filters)
        .order_by(*order)
        .limit(query.page_size)
        .offset((query.page - 1) * query.page_size)
    ).all()
    return rows, total
