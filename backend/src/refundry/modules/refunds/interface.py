"""Types for submitting and approving refunds. Nothing here changes a case yet."""

import datetime as dt
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol
from uuid import UUID


class RefundStatus(StrEnum):
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PAID = "PAID"


@dataclass(frozen=True, kw_only=True)
class Refund:
    id: UUID
    case_id: UUID
    refund_paise: int
    compensation_paise: int
    calculated_for: dt.date
    status: RefundStatus
    submitted_by: UUID
    decided_by: UUID | None
    rejection_reason: str | None


class RefundError(Exception):
    """The refund cannot move forward."""


class CaseNotReadyError(RefundError):
    """The case is not being investigated, or has no payment to refund."""


class RefundAlreadyExistsError(RefundError):
    """The case already has a refund waiting, approved or paid."""


class RefundNotFoundError(RefundError):
    pass


class SamePersonError(RefundError):
    """The approver submitted this refund."""


class AlreadyDecidedError(RefundError):
    """Someone has already approved or rejected it."""


class AmountOutOfDateError(RefundError):
    """What is owed has changed since it was submitted, so it must be submitted again."""


class RefundDesk(Protocol):
    """Each call changes the refund, the case and its history in one transaction."""

    def submit(self, case_id: UUID, by: UUID) -> Refund:
        """Raises CaseNotReadyError or RefundAlreadyExistsError.

        The amounts come from the rules. The caller cannot supply them.
        """
        ...

    def approve(self, refund_id: UUID, by: UUID) -> Refund:
        """Raises RefundNotFoundError, SamePersonError, AlreadyDecidedError or
        AmountOutOfDateError.
        """
        ...

    def reject(self, refund_id: UUID, by: UUID, reason: str) -> Refund:
        """Raises RefundNotFoundError, SamePersonError or AlreadyDecidedError."""
        ...
