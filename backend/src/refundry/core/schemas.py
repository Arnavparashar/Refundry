"""Types shared by every module's request and response schemas."""

from datetime import UTC
from enum import StrEnum
from typing import Annotated

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
)
from pydantic_core import PydanticCustomError

# Errors of this type carry a message written for staff, so the API may show it as it is.
STAFF_MESSAGE = "staff_message"

# The largest integer JavaScript holds exactly. It also fits a BIGINT.
MAX_PAISE = 2**53 - 1


def _reject_nul(value: str) -> str:
    # PostgreSQL text cannot hold this character, so it would otherwise fail as a server error.
    if "\x00" in value:
        raise PydanticCustomError(STAFF_MESSAGE, "Remove the unsupported characters.")
    return value


def _blank_to_none(value: object) -> object:
    return None if isinstance(value, str) and not value.strip() else value


# Goes after StringConstraints: a length limit placed after a validator changes its error type.
NoNul = AfterValidator(_reject_nul)
BlankAsNone = BeforeValidator(_blank_to_none)
UtcDatetime = Annotated[AwareDatetime, AfterValidator(lambda value: value.astimezone(UTC))]


class RequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


class PageQuery(BaseModel):
    # The upper limit keeps the row offset inside a BIGINT.
    page: int = Field(default=1, ge=1, le=1_000_000)
    page_size: int = Field(default=25, ge=1, le=100)


class Page[T](BaseModel):
    items: list[T]
    page: int
    page_size: int
    total: int = Field(description="Matching rows across all pages.")
