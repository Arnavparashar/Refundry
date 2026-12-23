"""Who is calling, and whether they may.

Each check depends on the one before it, so the order is always: signed in, CSRF, role. FastAPI
validates the request only after these have passed.
"""

from typing import Annotated

from fastapi import Depends, Header, Security

from refundry.core.clock import CurrentClock
from refundry.core.database import Transaction
from refundry.core.errors import AppError, ErrorCode
from refundry.core.security import check_csrf, session_cookie
from refundry.modules.auth import service
from refundry.modules.auth.schemas import Role
from refundry.modules.auth.service import CurrentSession


def signed_in(
    db: Transaction,
    clock: CurrentClock,
    token: Annotated[str | None, Security(session_cookie)],
) -> CurrentSession:
    return service.find_session(db, clock.now(), token)


SignedIn = Annotated[CurrentSession, Depends(signed_in)]


def _with_csrf(
    session: SignedIn,
    # Optional in the schema so that leaving it out gives CSRF_FAILED, not a validation error.
    x_csrf_token: Annotated[
        str,
        Header(
            alias="X-CSRF-Token",
            description="The session's csrf_token. The server refuses a missing or wrong value "
            "with 403 CSRF_FAILED.",
        ),
    ] = "",
) -> CurrentSession:
    check_csrf(session.csrf_token, x_csrf_token)
    return session


SignedInChange = Annotated[CurrentSession, Depends(_with_csrf)]


def _staff_only(session: SignedInChange) -> CurrentSession:
    if session.user.role is not Role.STAFF:
        raise AppError(ErrorCode.FORBIDDEN, "Only staff can do this.")
    return session


StaffChange = Annotated[CurrentSession, Depends(_staff_only)]
