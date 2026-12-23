import datetime as dt
from enum import StrEnum

from pydantic import BaseModel, Field


class RefundOutcome(StrEnum):
    DUE = "DUE"
    REVERSED = "REVERSED"
    NOT_FAILED = "NOT_FAILED"
    INCONSISTENT = "INCONSISTENT"


class RefundCalculation(BaseModel):
    refund_paise: int = Field(description="Zero when the payment has already reversed.")
    compensation_paise: int
    total_paise: int
    reversal_due_by: dt.date
    days_allowed: int = Field(description="Days after the payment date.")
    days_late: int
    compensation_per_day_paise: int
    calculated_for: dt.date = Field(
        description="The reversal date, or today in India if the payment has not reversed."
    )


class RefundAnswer(BaseModel):
    outcome: RefundOutcome
    calculation: RefundCalculation | None = Field(
        description="Null when the payment did not fail, or its record contradicts itself."
    )
