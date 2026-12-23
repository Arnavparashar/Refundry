from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from refundry.core.clock import CurrentClock, india_date
from refundry.core.database import Transaction
from refundry.core.errors import ErrorCode, error_responses
from refundry.core.request_id import RequestId
from refundry.core.routing import ApiRoute
from refundry.modules.audit.schemas import CaseEventList
from refundry.modules.auth.dependencies import StaffChange, signed_in
from refundry.modules.cases.schemas import (
    CaseCreate,
    CaseDetail,
    CaseList,
    CaseListQuery,
    LinkPayment,
)
from refundry.modules.cases.service import CaseService, Change
from refundry.modules.payments.dependencies import Payments

router = APIRouter(
    prefix="/cases", tags=["cases"], dependencies=[Depends(signed_in)], route_class=ApiRoute
)


def _case_service(db: Transaction, payments: Payments, clock: CurrentClock) -> CaseService:
    return CaseService(db, payments, india_date(clock.now()))


def _staff_change(session: StaffChange, request_id: RequestId, clock: CurrentClock) -> Change:
    return Change(actor_id=session.user.id, request_id=request_id, at=clock.now())


Cases = Annotated[CaseService, Depends(_case_service)]
ByStaff = Annotated[Change, Depends(_staff_change)]


@router.get(
    "",
    operation_id="listCases",
    summary="List cases",
    responses=error_responses(ErrorCode.NOT_AUTHENTICATED, ErrorCode.VALIDATION_FAILED),
)
def list_cases(query: Annotated[CaseListQuery, Query()], cases: Cases) -> CaseList:
    return cases.search(query)


@router.post(
    "",
    operation_id="createCase",
    summary="Open a case",
    description="Staff only. Links the payment when payment_reference matches one. "
    "Otherwise the case keeps the reported reference and has no payment.",
    status_code=status.HTTP_201_CREATED,
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED,
        ErrorCode.FORBIDDEN,
        ErrorCode.CSRF_FAILED,
        ErrorCode.PAYMENT_ALREADY_LINKED,
        ErrorCode.VALIDATION_FAILED,
    ),
)
def create_case(body: CaseCreate, by: ByStaff, cases: Cases) -> CaseDetail:
    return cases.create(body, by)


@router.get(
    "/{case_id}",
    operation_id="getCase",
    summary="Get a case",
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED, ErrorCode.CASE_NOT_FOUND, ErrorCode.VALIDATION_FAILED
    ),
)
def get_case(case_id: UUID, cases: Cases) -> CaseDetail:
    return cases.get(case_id)


@router.post(
    "/{case_id}/start",
    operation_id="startCase",
    summary="Start investigating a case",
    description="Staff only. Moves a NEW case to INVESTIGATING and assigns it to the caller.",
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED,
        ErrorCode.FORBIDDEN,
        ErrorCode.CSRF_FAILED,
        ErrorCode.CASE_NOT_FOUND,
        ErrorCode.INVALID_TRANSITION,
        ErrorCode.VALIDATION_FAILED,
    ),
)
def start_case(case_id: UUID, by: ByStaff, cases: Cases) -> CaseDetail:
    return cases.start(case_id, by)


@router.post(
    "/{case_id}/payment",
    operation_id="linkPayment",
    summary="Link or replace the payment",
    description="Staff only. Allowed while the case is NEW or INVESTIGATING.",
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED,
        ErrorCode.FORBIDDEN,
        ErrorCode.CSRF_FAILED,
        ErrorCode.CASE_NOT_FOUND,
        ErrorCode.PAYMENT_NOT_FOUND,
        ErrorCode.INVALID_TRANSITION,
        ErrorCode.PAYMENT_ALREADY_LINKED,
        ErrorCode.VALIDATION_FAILED,
    ),
)
def link_payment(case_id: UUID, body: LinkPayment, by: ByStaff, cases: Cases) -> CaseDetail:
    return cases.link_payment(case_id, body.payment_id, by)


@router.get(
    "/{case_id}/events",
    operation_id="listCaseEvents",
    summary="Get a case's history",
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED, ErrorCode.CASE_NOT_FOUND, ErrorCode.VALIDATION_FAILED
    ),
)
def list_case_events(case_id: UUID, cases: Cases) -> CaseEventList:
    return cases.history(case_id)
