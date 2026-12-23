from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, Identity, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from refundry.core.database import Base, one_of, trimmed
from refundry.modules.audit.schemas import CaseEventKind


class CaseEventRow(Base):
    __tablename__ = "case_events"
    __table_args__ = (
        one_of("kind", CaseEventKind),
        CheckConstraint("jsonb_typeof(details) = 'object'", name="details"),
        trimmed("request_id", 1, 64),
        Index("ix_case_events_case_id_position", "case_id", "position"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # The order rows were written in. Two events of one request share the same time.
    position: Mapped[int] = mapped_column(Identity(always=True))
    case_id: Mapped[UUID] = mapped_column(ForeignKey("cases.id"))
    actor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str]
    details: Mapped[dict[str, Any]] = mapped_column(JSONB)
    request_id: Mapped[str]
    occurred_at: Mapped[datetime]
