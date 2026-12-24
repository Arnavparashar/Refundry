from collections.abc import Collection, Mapping, Sequence
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from refundry.core.clock import india_day_bounds
from refundry.core.errors import AppError, ErrorCode
from refundry.modules.payments import repository
from refundry.modules.payments.models import Payment
from refundry.modules.payments.schemas import (
    EventOutcome,
    LinkedCase,
    LinkedCaseLookup,
    PaymentBrief,
    PaymentDetail,
    PaymentEvent,
    PaymentEventKind,
    PaymentList,
    PaymentSearchQuery,
    PaymentSummary,
    PaymentType,
)


def mask_upi_id(upi_id: str) -> str:
    """Keep at most two characters of the name, and never the whole name."""
    name, _, handle = upi_id.partition("@")
    return f"{name[: min(2, len(name) - 1)]}***@{handle}"


def _brief_fields(payment: Payment) -> dict[str, Any]:
    return {
        "id": payment.id,
        "reference": payment.reference,
        "amount_paise": payment.amount_paise,
        "payment_type": PaymentType(payment.payment_type),
    }


def _summary_fields(payment: Payment, linked_case: LinkedCase | None) -> dict[str, Any]:
    return {
        **_brief_fields(payment),
        "payer_name": payment.payer_name,
        "payer_upi_id_masked": mask_upi_id(payment.payer_upi_id),
        "payee_name": payment.payee_name,
        "payee_upi_id_masked": mask_upi_id(payment.payee_upi_id),
        "paid_at": payment.paid_at,
        "linked_case": linked_case,
    }


class PaymentService:
    def __init__(self, db: Session, linked_cases: LinkedCaseLookup) -> None:
        self._db = db
        self._linked_cases = linked_cases

    def search(self, query: PaymentSearchQuery) -> PaymentList:
        rows, total = repository.search(
            self._db,
            reference=query.reference,
            amount_paise=query.amount_paise,
            paid_between=None if query.date is None else india_day_bounds(query.date),
            limit=query.page_size,
            offset=(query.page - 1) * query.page_size,
        )
        linked = self._linked_cases([row.id for row in rows])
        return PaymentList(
            items=[PaymentSummary(**_summary_fields(row, linked.get(row.id))) for row in rows],
            page=query.page,
            page_size=query.page_size,
            total=total,
        )

    def get(self, payment_id: UUID) -> PaymentDetail:
        payment = repository.by_id(self._db, payment_id)
        if payment is None:
            raise AppError(ErrorCode.PAYMENT_NOT_FOUND, "That payment was not found.")
        return self._details([payment])[payment.id]

    def get_many(self, payment_ids: Collection[UUID]) -> Mapping[UUID, PaymentDetail]:
        if not payment_ids:
            return {}
        return self._details(repository.by_ids(self._db, payment_ids))

    def find_by_reference(self, reference: str) -> PaymentBrief | None:
        payment = repository.by_reference(self._db, reference)
        return None if payment is None else PaymentBrief(**_brief_fields(payment))

    def _details(self, payments: Sequence[Payment]) -> Mapping[UUID, PaymentDetail]:
        ids = [payment.id for payment in payments]
        linked = self._linked_cases(ids)
        events: dict[UUID, list[PaymentEvent]] = {id_: [] for id_ in ids}
        for event in repository.events(self._db, ids):
            events[event.payment_id].append(
                PaymentEvent(
                    id=event.id,
                    kind=PaymentEventKind(event.kind),
                    outcome=EventOutcome(event.outcome),
                    amount_paise=event.amount_paise,
                    occurred_at=event.occurred_at,
                )
            )
        return {
            payment.id: PaymentDetail(
                **_summary_fields(payment, linked.get(payment.id)), events=events[payment.id]
            )
            for payment in payments
        }
