from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from refundry.core.errors import ErrorCode, error_responses, not_implemented
from refundry.core.security import SIGNED_IN
from refundry.modules.payments.schemas import PaymentDetail, PaymentList, PaymentSearchQuery

router = APIRouter(prefix="/payments", tags=["payments"], dependencies=[SIGNED_IN])


@router.get(
    "",
    operation_id="searchPayments",
    summary="Search payments",
    description="Needs at least one of reference, amount_paise and date. "
    "A payment must match every filter given.",
    responses=error_responses(ErrorCode.NOT_AUTHENTICATED, ErrorCode.VALIDATION_FAILED),
)
def search_payments(query: Annotated[PaymentSearchQuery, Query()]) -> PaymentList:
    not_implemented()


@router.get(
    "/{payment_id}",
    operation_id="getPayment",
    summary="Get a payment and its timeline",
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED, ErrorCode.PAYMENT_NOT_FOUND, ErrorCode.VALIDATION_FAILED
    ),
)
def get_payment(payment_id: UUID) -> PaymentDetail:
    not_implemented()
