from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

from refundry.core.schemas import (
    BlankAsNone,
    NoNul,
    Page,
    PageQuery,
    RequestBody,
    SortOrder,
    UtcDatetime,
)
from refundry.modules.auth.schemas import UserRef
from refundry.modules.payments.schemas import PaymentBrief, PaymentDetail, PaymentReference
from refundry.modules.rules.schemas import RefundAnswer


class CaseStatus(StrEnum):
    NEW = "NEW"
    INVESTIGATING = "INVESTIGATING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    APPROVED = "APPROVED"
    REFUNDED = "REFUNDED"
    REJECTED = "REJECTED"
    CLOSED = "CLOSED"


class CaseSort(StrEnum):
    CREATED_AT = "created_at"
    REFERENCE = "reference"
    CUSTOMER_NAME = "customer_name"
    STATUS = "status"
    DEADLINE = "deadline"


class CaseGroup(StrEnum):
    """Which cases need what. A payment that did not fail, or whose record contradicts itself, is
    in none of them."""

    LATE = "LATE"
    ON_TIME = "ON_TIME"
    NO_PAYMENT = "NO_PAYMENT"
    RETURNED = "RETURNED"


class CaseCreate(RequestBody):
    customer_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120), NoNul
    ]
    complaint: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=10, max_length=4000), NoNul
    ]
    payment_reference: Annotated[PaymentReference | None, BlankAsNone] = Field(
        default=None, description="As the customer gave it. Blank means none."
    )


class LinkPayment(RequestBody):
    payment_id: UUID


class _CaseBase(BaseModel):
    id: UUID
    reference: str = Field(examples=["RF-000123"])
    customer_name: str
    status: CaseStatus
    assignee: UserRef | None
    reported_payment_reference: str | None = Field(
        description="What the customer reported. It may match no payment."
    )
    created_at: UtcDatetime
    refund: RefundAnswer | None = Field(
        description="What the linked payment is owed today. Null when no payment is linked."
    )


class CaseSummary(_CaseBase):
    payment: PaymentBrief | None


class CaseDetail(_CaseBase):
    complaint: str
    payment: PaymentDetail | None
    created_by: UserRef
    updated_at: UtcDatetime


class GroupCounts(BaseModel):
    """Cases matching the search and status, whichever group was asked for."""

    all: int
    late: int = Field(description="Not reversed, and past the deadline.")
    on_time: int = Field(description="Not reversed, with the deadline today or later.")
    no_payment: int
    returned: int


class CaseList(Page[CaseSummary]):
    groups: GroupCounts


class CaseListQuery(PageQuery):
    q: Annotated[
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=120), NoNul] | None,
        BlankAsNone,
    ] = Field(
        default=None,
        description="Matches case reference, customer name or reported payment reference.",
    )
    status: list[CaseStatus] = Field(default=[], description="Repeat to include several.")
    group: CaseGroup | None = None
    sort: CaseSort = Field(
        default=CaseSort.CREATED_AT,
        description="By deadline, cases with nothing to reverse always come last.",
    )
    order: SortOrder = SortOrder.DESC
