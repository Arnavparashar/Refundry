from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, Index, Sequence
from sqlalchemy.orm import Mapped, mapped_column

from refundry.core.database import Base, one_of, trimmed
from refundry.modules.cases.schemas import CaseStatus

case_numbers = Sequence("case_reference_seq", metadata=Base.metadata)


class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint("reference ~ '^RF-[0-9]{6,}$'", name="reference"),
        trimmed("customer_name", 2, 120),
        trimmed("complaint", 10, 4000),
        CheckConstraint(
            "reported_payment_reference ~ '^[0-9]{12}$'", name="reported_payment_reference"
        ),
        one_of("status", CaseStatus),
        CheckConstraint(
            "status <> 'INVESTIGATING' OR assignee_id IS NOT NULL", name="investigating_assignee"
        ),
        # The list's default order.
        Index("ix_cases_created_at_id", "created_at", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    reference: Mapped[str] = mapped_column(unique=True)
    customer_name: Mapped[str]
    complaint: Mapped[str]
    reported_payment_reference: Mapped[str | None]
    payment_id: Mapped[UUID | None] = mapped_column(ForeignKey("payments.id"), unique=True)
    status: Mapped[str]
    assignee_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    created_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]
