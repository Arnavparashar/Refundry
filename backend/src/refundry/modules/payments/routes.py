from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from refundry.core.errors import ErrorCode, error_responses
from refundry.core.routing import ApiRoute
from refundry.modules.auth.dependencies import signed_in
from refundry.modules.payments.dependencies import Payments
from refundry.modules.payments.schemas import PaymentDetail, PaymentList, PaymentSearchQuery

router = APIRouter(
    prefix="/payments",
    tags=["payments"],
    dependencies=[Depends(signed_in)],
    route_class=ApiRoute,
)


@router.get(
    "",
    operation_id="searchPayments",
    summary="Search payments",
    description="Needs at least one of reference, amount_paise and date. "
    "A payment must match every filter given.",
    responses=error_responses(ErrorCode.NOT_AUTHENTICATED, ErrorCode.VALIDATION_FAILED),
)
def search_payments(
    query: Annotated[PaymentSearchQuery, Query()], payments: Payments
) -> PaymentList:
    return payments.search(query)


@router.get(
    "/{payment_id}",
    operation_id="getPayment",
    summary="Get a payment and its timeline",
    responses=error_responses(
        ErrorCode.NOT_AUTHENTICATED, ErrorCode.PAYMENT_NOT_FOUND, ErrorCode.VALIDATION_FAILED
    ),
)
def get_payment(payment_id: UUID, payments: Payments) -> PaymentDetail:
    return payments.get(payment_id)
