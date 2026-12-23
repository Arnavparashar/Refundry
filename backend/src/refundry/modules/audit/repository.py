from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from refundry.modules.audit.models import CaseEventRow


def add(db: Session, event: CaseEventRow) -> None:
    db.add(event)
    db.flush()


def for_case(db: Session, case_id: UUID) -> Sequence[CaseEventRow]:
    return db.scalars(
        select(CaseEventRow).where(CaseEventRow.case_id == case_id).order_by(CaseEventRow.position)
    ).all()
