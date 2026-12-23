"""The session cookie and CSRF header, as the API describes them.

Neither is checked yet: every protected route still answers NOT_IMPLEMENTED.
"""

from typing import Annotated

from fastapi import Depends, Header, Security
from fastapi.security import APIKeyCookie

SESSION_COOKIE = "refundry_session"

_session_cookie = APIKeyCookie(
    name=SESSION_COOKIE,
    scheme_name="SessionCookie",
    description="Set by login. Secure, HttpOnly, SameSite=Lax.",
    auto_error=False,
)


def _csrf_header(
    x_csrf_token: Annotated[
        str,
        Header(
            alias="X-CSRF-Token",
            description="The session's csrf_token. The server refuses a missing or wrong value "
            "with 403 CSRF_FAILED.",
        ),
    ] = "",
) -> None:
    """Optional in the schema so that leaving it out gives CSRF_FAILED, not a validation error."""


SIGNED_IN = Security(_session_cookie)
CSRF = Depends(_csrf_header)
