from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from refundry.core.database import Base, one_of, trimmed
from refundry.modules.payments.schemas import EventOutcome, PaymentEventKind, PaymentType


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("reference ~ '^[0-9]{12}$'", name="reference"),
        CheckConstraint("amount_paise > 0", name="amount_paise"),
        one_of("payment_type", PaymentType),
        trimmed("payer_name", 1, 120),
        trimmed("payee_name", 1, 120),
        CheckConstraint("payer_upi_id ~ '^[^@[:space:]]+@[^@[:space:]]+$'", name="payer_upi_id"),
        CheckConstraint("payee_upi_id ~ '^[^@[:space:]]+@[^@[:space:]]+$'", name="payee_upi_id"),
        Index("ix_payments_amount_paise", "amount_paise"),
        Index("ix_payments_paid_at", "paid_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    reference: Mapped[str] = mapped_column(unique=True)
    amount_paise: Mapped[int]
    payment_type: Mapped[str]
    payer_name: Mapped[str]
    payer_upi_id: Mapped[str]
    payee_name: Mapped[str]
    payee_upi_id: Mapped[str]
    paid_at: Mapped[datetime]


class PaymentEventRow(Base):
    __tablename__ = "payment_events"
    __table_args__ = (
        one_of("kind", PaymentEventKind),
        one_of("outcome", EventOutcome),
        CheckConstraint("amount_paise > 0", name="amount_paise"),
        Index("ix_payment_events_payment_id", "payment_id"),
        Index(
            "uq_payment_events_one_success",
            "payment_id",
            "kind",
            unique=True,
            postgresql_where=text("outcome = 'SUCCEEDED'"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    payment_id: Mapped[UUID] = mapped_column(ForeignKey("payments.id"))
    kind: Mapped[str]
    outcome: Mapped[str]
    amount_paise: Mapped[int]
    occurred_at: Mapped[datetime]
