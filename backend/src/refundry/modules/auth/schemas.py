from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

from refundry.core.schemas import NoNul, RequestBody


class Role(StrEnum):
    STAFF = "STAFF"
    APPROVER = "APPROVER"


class UserRef(BaseModel):
    """A user as other modules show them."""

    id: UUID
    display_name: str


class SessionUser(BaseModel):
    id: UUID
    username: str
    display_name: str
    role: Role


class LoginRequest(RequestBody):
    username: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64), NoNul
    ]
    # The upper limit bounds the work of hashing a hostile value.
    password: Annotated[str, Field(min_length=1, max_length=256, repr=False)]


class DemoRequest(RequestBody):
    role: Role


class SessionResponse(BaseModel):
    user: SessionUser
    csrf_token: str = Field(
        description="Send as X-CSRF-Token on every request that changes something."
    )
