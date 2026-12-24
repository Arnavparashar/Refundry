from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID

import psycopg
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from refundry.core.errors import AppError, ErrorCode
from refundry.modules.audit import service as audit
from refundry.modules.audit.schemas import (
    CaseCreatedDetails,
    CaseEventList,
    InvestigationStartedDetails,
    PaymentLinkedDetails,
)
from refundry.modules.auth import service as auth
from refundry.modules.auth.schemas import UserRef
from refundry.modules.cases import repository
from refundry.modules.cases.models import Case
from refundry.modules.cases.schemas import (
    CaseCreate,
    CaseDetail,
    CaseGroup,
    CaseList,
    CaseListQuery,
    CaseStatus,
    CaseSummary,
    GroupCounts,
)
from refundry.modules.cases.transitions import check_can_link_payment, check_transition
from refundry.modules.payments.schemas import (
    LinkedCase,
    LinkedCaseLookup,
    PaymentBrief,
    PaymentDetail,
)
from refundry.modules.payments.service import PaymentService
from refundry.modules.rules.schemas import RefundAnswer
from refundry.modules.rules.service import late_if_paid_before, refund_for


def linked_case_lookup(db: Session) -> LinkedCaseLookup:
    def lookup(payment_ids: Collection[UUID]) -> Mapping[UUID, LinkedCase]:
        if not payment_ids:
            return {}
        return {
            case.payment_id: LinkedCase(id=case.id, reference=case.reference)
            for case in repository.linked_to(db, payment_ids)
            if case.payment_id is not None
        }

    return lookup


@dataclass(frozen=True)
class Change:
    """Who is making a change, in which request, and when."""

    actor_id: UUID
    request_id: str
    at: datetime


def _already_linked(case_reference: str | None) -> AppError:
    holder = f"case {case_reference}" if case_reference else "another case"
    return AppError(
        ErrorCode.PAYMENT_ALREADY_LINKED, f"That payment is already linked to {holder}."
    )


def _constraint(exc: IntegrityError) -> str | None:
    return exc.orig.diag.constraint_name if isinstance(exc.orig, psycopg.Error) else None


def _base_fields(case: Case, users: Mapping[UUID, UserRef]) -> dict[str, Any]:
    return {
        "id": case.id,
        "reference": case.reference,
        "customer_name": case.customer_name,
        "status": CaseStatus(case.status),
        "assignee": users[case.assignee_id] if case.assignee_id else None,
        "reported_payment_reference": case.reported_payment_reference,
        "created_at": case.created_at,
    }


class CaseService:
    def __init__(self, db: Session, payments: PaymentService, today: date) -> None:
        """`today` is the date in India."""
        self._db = db
        self._payments = payments
        self._today = today

    def search(self, query: CaseListQuery) -> CaseList:
        rows, total, counts = repository.search(self._db, query, late_if_paid_before(self._today))
        users = auth.user_refs(self._db, {row.assignee_id for row in rows if row.assignee_id})
        payments = self._payments.get_many([row.payment_id for row in rows if row.payment_id])
        return CaseList(
            items=[
                self._summary(row, users, payments[row.payment_id] if row.payment_id else None)
                for row in rows
            ],
            page=query.page,
            page_size=query.page_size,
            total=counts[query.group] if query.group else total,
            groups=GroupCounts(
                all=total,
                late=counts[CaseGroup.LATE],
                on_time=counts[CaseGroup.ON_TIME],
                no_payment=counts[CaseGroup.NO_PAYMENT],
                returned=counts[CaseGroup.RETURNED],
            ),
        )

    def get(self, case_id: UUID) -> CaseDetail:
        return self._detail(self._found(repository.by_id(self._db, case_id)))

    def history(self, case_id: UUID) -> CaseEventList:
        self._found(repository.by_id(self._db, case_id))
        return audit.history(self._db, case_id)

    def create(self, body: CaseCreate, by: Change) -> CaseDetail:
        reported = body.payment_reference
        payment = self._payments.find_by_reference(reported) if reported else None
        if payment is not None:
            self._check_payment_is_free(payment.id)
        case = Case(
            reference=repository.next_reference(self._db),
            customer_name=body.customer_name,
            complaint=body.complaint,
            reported_payment_reference=reported,
            status=CaseStatus.NEW.value,
            created_by_id=by.actor_id,
            created_at=by.at,
            updated_at=by.at,
        )
        self._save(case, payment.id if payment else None)
        self._record(case, by, CaseCreatedDetails(reported_payment_reference=reported))
        if payment is not None:
            self._record(
                case,
                by,
                PaymentLinkedDetails(
                    payment_reference=payment.reference, previous_payment_reference=None
                ),
            )
        return self._detail(case)

    def start(self, case_id: UUID, by: Change) -> CaseDetail:
        case = self._found(repository.lock(self._db, case_id))
        check_transition(CaseStatus(case.status), CaseStatus.INVESTIGATING)
        case.status = CaseStatus.INVESTIGATING.value
        case.assignee_id = by.actor_id
        case.updated_at = by.at
        self._db.flush()
        self._record(case, by, InvestigationStartedDetails())
        return self._detail(case)

    def link_payment(self, case_id: UUID, payment_id: UUID, by: Change) -> CaseDetail:
        case = self._found(repository.lock(self._db, case_id))
        check_can_link_payment(CaseStatus(case.status))
        payment = self._payments.get(payment_id)
        if case.payment_id == payment.id:
            return self._detail(case)
        self._check_payment_is_free(payment.id)
        previous = self._payments.get(case.payment_id) if case.payment_id else None
        case.updated_at = by.at
        self._save(case, payment.id)
        self._record(
            case,
            by,
            PaymentLinkedDetails(
                payment_reference=payment.reference,
                previous_payment_reference=previous.reference if previous else None,
            ),
        )
        return self._detail(case)

    @staticmethod
    def _found(case: Case | None) -> Case:
        if case is None:
            raise AppError(ErrorCode.CASE_NOT_FOUND, "That case was not found.")
        return case

    def _check_payment_is_free(self, payment_id: UUID) -> None:
        for holder in repository.linked_to(self._db, [payment_id]):
            raise _already_linked(holder.reference)

    def _save(self, case: Case, payment_id: UUID | None) -> None:
        """Write the case. Another request may have taken the payment since it was checked."""
        try:
            with self._db.begin_nested():
                # Set inside the savepoint: begin_nested() writes pending changes before it.
                case.payment_id = payment_id
                self._db.add(case)
                self._db.flush()
        except IntegrityError as exc:
            if payment_id is None or _constraint(exc) != "uq_cases_payment_id":
                raise
            self._check_payment_is_free(payment_id)
            raise _already_linked(None) from exc

    def _record(self, case: Case, by: Change, details: audit.Details) -> None:
        audit.record(
            self._db,
            details,
            case_id=case.id,
            actor_id=by.actor_id,
            request_id=by.request_id,
            occurred_at=by.at,
        )

    def _refund(self, payment: PaymentDetail | None) -> RefundAnswer | None:
        return refund_for(payment, self._today) if payment else None

    def _summary(
        self, case: Case, users: Mapping[UUID, UserRef], payment: PaymentDetail | None
    ) -> CaseSummary:
        return CaseSummary(
            **_base_fields(case, users),
            payment=PaymentBrief(**payment.model_dump(include=set(PaymentBrief.model_fields)))
            if payment
            else None,
            refund=self._refund(payment),
        )

    def _detail(self, case: Case) -> CaseDetail:
        ids = {case.created_by_id, *([case.assignee_id] if case.assignee_id else [])}
        users = auth.user_refs(self._db, ids)
        payment = self._payments.get(case.payment_id) if case.payment_id else None
        return CaseDetail(
            **_base_fields(case, users),
            complaint=case.complaint,
            payment=payment,
            refund=self._refund(payment),
            created_by=users[case.created_by_id],
            updated_at=case.updated_at,
        )
