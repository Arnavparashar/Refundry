from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from refundry.core.schemas import UtcDatetime
from refundry.modules.auth.schemas import UserRef


class CaseEventKind(StrEnum):
    CASE_CREATED = "CASE_CREATED"
    INVESTIGATION_STARTED = "INVESTIGATION_STARTED"
    PAYMENT_LINKED = "PAYMENT_LINKED"


class CaseCreatedDetails(BaseModel):
    reported_payment_reference: str | None


class InvestigationStartedDetails(BaseModel):
    """Nothing to add: the actor and time say it all."""


class PaymentLinkedDetails(BaseModel):
    payment_reference: str
    previous_payment_reference: str | None = Field(
        description="The payment this one replaced, if any."
    )


class _EventBase(BaseModel):
    id: UUID
    actor: UserRef
    occurred_at: UtcDatetime
    request_id: str


class CaseCreatedEvent(_EventBase):
    kind: Literal[CaseEventKind.CASE_CREATED]
    details: CaseCreatedDetails


class InvestigationStartedEvent(_EventBase):
    kind: Literal[CaseEventKind.INVESTIGATION_STARTED]
    details: InvestigationStartedDetails


class PaymentLinkedEvent(_EventBase):
    kind: Literal[CaseEventKind.PAYMENT_LINKED]
    details: PaymentLinkedDetails


# A `type` alias, so the schema gets a component named CaseEvent.
type CaseEvent = Annotated[
    CaseCreatedEvent | InvestigationStartedEvent | PaymentLinkedEvent,
    Field(discriminator="kind"),
]


class CaseEventList(BaseModel):
    items: list[CaseEvent] = Field(description="Oldest first.")
