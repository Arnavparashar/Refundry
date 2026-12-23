import datetime as dt
import re
from collections.abc import Collection, Mapping
from enum import StrEnum
from typing import Annotated, Protocol, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    StringConstraints,
    WithJsonSchema,
    model_validator,
)
from pydantic_core import PydanticCustomError

from refundry.core.schemas import (
    MAX_PAISE,
    STAFF_MESSAGE,
    BlankAsNone,
    Page,
    PageQuery,
    UtcDatetime,
)


def _check_reference(value: str) -> str:
    if not re.fullmatch(r"[0-9]{12}", value):
        raise PydanticCustomError(STAFF_MESSAGE, "Enter the 12-digit payment reference.")
    return value


PaymentReference = Annotated[
    str,
    StringConstraints(strip_whitespace=True),
    AfterValidator(_check_reference),
    WithJsonSchema({"type": "string", "pattern": "^[0-9]{12}$"}),
]


class PaymentType(StrEnum):
    PERSON = "PERSON"
    MERCHANT = "MERCHANT"


class PaymentEventKind(StrEnum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"
    REVERSAL = "REVERSAL"


class EventOutcome(StrEnum):
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class LinkedCase(BaseModel):
    id: UUID
    reference: str


class LinkedCaseLookup(Protocol):
    """How payments learns which case holds a payment without importing `cases`.

    `cases` implements this and `main.py` connects the two.
    """

    def __call__(self, payment_ids: Collection[UUID]) -> Mapping[UUID, LinkedCase]: ...


class PaymentBrief(BaseModel):
    id: UUID
    reference: str
    amount_paise: int
    payment_type: PaymentType


class PaymentSummary(PaymentBrief):
    payer_name: str
    payer_upi_id_masked: str = Field(examples=["ra***@simbank"])
    payee_name: str
    payee_upi_id_masked: str = Field(examples=["ra***@simbank"])
    paid_at: UtcDatetime
    linked_case: LinkedCase | None = Field(
        description="The case that already holds this payment. A payment has at most one."
    )


class PaymentEvent(BaseModel):
    id: UUID
    kind: PaymentEventKind
    outcome: EventOutcome
    amount_paise: int
    occurred_at: UtcDatetime


class PaymentDetail(PaymentSummary):
    events: list[PaymentEvent] = Field(description="Oldest first.")


class PaymentList(Page[PaymentSummary]):
    pass


class PaymentSearchQuery(PageQuery):
    reference: Annotated[PaymentReference | None, BlankAsNone] = None
    amount_paise: int | None = Field(default=None, gt=0, le=MAX_PAISE)
    # Bounded so that turning the day into UTC times cannot overflow.
    date: dt.date | None = Field(
        default=None,
        ge=dt.date(2000, 1, 1),
        le=dt.date(2100, 1, 1),
        description="The day of payment on the calendar in India (Asia/Kolkata).",
    )

    @model_validator(mode="after")
    def _need_a_filter(self) -> Self:
        if self.reference is None and self.amount_paise is None and self.date is None:
            raise PydanticCustomError(
                STAFF_MESSAGE, "Enter a payment reference, an amount or a date."
            )
        return self
