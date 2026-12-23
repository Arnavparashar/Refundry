"""Types for the double-entry ledger. Nothing here moves money yet."""

import datetime as dt
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol
from uuid import UUID


class Side(StrEnum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


@dataclass(frozen=True, kw_only=True)
class Entry:
    account: str
    side: Side
    amount_paise: int


@dataclass(frozen=True, kw_only=True)
class Posting:
    """Entries that belong together. Debits must equal credits."""

    idempotency_key: str
    """Names the payment being made, such as one refund. The same key never pays twice."""
    entries: tuple[Entry, ...]


@dataclass(frozen=True, kw_only=True)
class PostedTransaction:
    id: UUID
    idempotency_key: str
    entries: tuple[Entry, ...]
    posted_at: dt.datetime


class LedgerError(Exception):
    """Nothing was posted."""


class InvalidPostingError(LedgerError):
    """Debits and credits differ, or an amount is not positive."""


class UnknownAccountError(LedgerError):
    pass


class IdempotencyConflictError(LedgerError):
    """The key was already used for different entries."""


class Ledger(Protocol):
    def post(self, posting: Posting) -> PostedTransaction:
        """Record all the entries or none, inside the caller's transaction.

        Posting the same key and entries again returns the first result and records nothing.
        Raises InvalidPostingError, UnknownAccountError or IdempotencyConflictError.
        """
        ...

    def balance_paise(self, account: str) -> int:
        """Debits minus credits. Raises UnknownAccountError."""
        ...
