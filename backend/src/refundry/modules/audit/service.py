from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from refundry.modules.audit import repository
from refundry.modules.audit.models import CaseEventRow
from refundry.modules.audit.schemas import (
    CaseCreatedDetails,
    CaseEventKind,
    CaseEventList,
    InvestigationStartedDetails,
    PaymentLinkedDetails,
)
from refundry.modules.auth import service as auth

type Details = CaseCreatedDetails | InvestigationStartedDetails | PaymentLinkedDetails

_KINDS: dict[type[Details], CaseEventKind] = {
    CaseCreatedDetails: CaseEventKind.CASE_CREATED,
    InvestigationStartedDetails: CaseEventKind.INVESTIGATION_STARTED,
    PaymentLinkedDetails: CaseEventKind.PAYMENT_LINKED,
}


def record(
    db: Session,
    details: Details,
    *,
    case_id: UUID,
    actor_id: UUID,
    request_id: str,
    occurred_at: datetime,
) -> None:
    """Add a history row in the caller's transaction, so both commit or neither does."""
    repository.add(
        db,
        CaseEventRow(
            case_id=case_id,
            actor_id=actor_id,
            kind=_KINDS[type(details)].value,
            details=details.model_dump(mode="json"),
            request_id=request_id,
            occurred_at=occurred_at,
        ),
    )


def history(db: Session, case_id: UUID) -> CaseEventList:
    rows = repository.for_case(db, case_id)
    actors = auth.user_refs(db, {row.actor_id for row in rows})
    return CaseEventList.model_validate(
        {
            "items": [
                {
                    "id": row.id,
                    "kind": row.kind,
                    "actor": actors[row.actor_id],
                    "details": row.details,
                    "occurred_at": row.occurred_at,
                    "request_id": row.request_id,
                }
                for row in rows
            ]
        }
    )
