from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from refundry.core.errors import ErrorCode, error_responses, not_implemented
from refundry.core.security import CSRF, SIGNED_IN
from refundry.modules.audit.schemas import CaseEventList
from refundry.modules.cases.schemas import (
    CaseCreate,
    CaseDetail,
    CaseList,
    CaseListQuery,
    LinkPayment,
)

router = APIRouter(prefix="/cases", tags=["cases"], dependencies=[SIGNED_IN])


@router.get(
    "",
    operation_id="listCases",
    summary="List cases",
    responses=error_responses(ErrorCode.NOT_AUTHENTICATED, ErrorCode.VALIDATION_FAILED),
)
def list_cases(query: Annotated[CaseListQuery, Query()]) -> CaseList:
    not_implemented()


@router.post(
    "",
    operation_id="createCase",
    summary="Open a case",
    description="Staff only. Links the payment when payment_reference matches one. "
    "Otherwise the case keeps the reported reference and has no payment.",
    status_code=status.HTTP_201_CREATED,
    dependencies=[CSRF],
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED,
        ErrorCode.FORBIDDEN,
        ErrorCode.CSRF_FAILED,
        ErrorCode.PAYMENT_ALREADY_LINKED,
        ErrorCode.VALIDATION_FAILED,
    ),
)
def create_case(body: CaseCreate) -> CaseDetail:
    not_implemented()


@router.get(
    "/{case_id}",
    operation_id="getCase",
    summary="Get a case",
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED, ErrorCode.CASE_NOT_FOUND, ErrorCode.VALIDATION_FAILED
    ),
)
def get_case(case_id: UUID) -> CaseDetail:
    not_implemented()


@router.post(
    "/{case_id}/start",
    operation_id="startCase",
    summary="Start investigating a case",
    description="Staff only. Moves a NEW case to INVESTIGATING and assigns it to the caller.",
    dependencies=[CSRF],
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED,
        ErrorCode.FORBIDDEN,
        ErrorCode.CSRF_FAILED,
        ErrorCode.CASE_NOT_FOUND,
        ErrorCode.INVALID_TRANSITION,
        ErrorCode.VALIDATION_FAILED,
    ),
)
def start_case(case_id: UUID) -> CaseDetail:
    not_implemented()


@router.post(
    "/{case_id}/payment",
    operation_id="linkPayment",
    summary="Link or replace the payment",
    description="Staff only. Allowed while the case is NEW or INVESTIGATING.",
    dependencies=[CSRF],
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
def link_payment(case_id: UUID, body: LinkPayment) -> CaseDetail:
    not_implemented()


@router.get(
    "/{case_id}/events",
    operation_id="listCaseEvents",
    summary="Get a case's history",
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED, ErrorCode.CASE_NOT_FOUND, ErrorCode.VALIDATION_FAILED
    ),
)
def list_case_events(case_id: UUID) -> CaseEventList:
    not_implemented()
