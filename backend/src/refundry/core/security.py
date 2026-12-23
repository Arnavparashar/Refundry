"""Session tokens, CSRF tokens and the Origin check."""

import hashlib
import hmac
import secrets

from fastapi import Request
from fastapi.security import APIKeyCookie

from refundry.core.errors import AppError, ErrorCode

SESSION_COOKIE = "refundry_session"

session_cookie = APIKeyCookie(
    name=SESSION_COOKIE,
    scheme_name="SessionCookie",
    description="Set by login. Secure, HttpOnly, SameSite=Lax.",
    auto_error=False,
)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def csrf_token_for(session_token: str) -> str:
    """Derived, so it needs no storage. It does not reveal the session token."""
    return hmac.new(session_token.encode(), b"refundry-csrf", hashlib.sha256).hexdigest()


def csrf_failed() -> AppError:
    return AppError(
        ErrorCode.CSRF_FAILED, "This request could not be verified. Reload the page and try again."
    )


def check_csrf(expected: str, sent: str) -> None:
    if not hmac.compare_digest(expected.encode(), sent.encode()):
        raise csrf_failed()


def check_origin(request: Request) -> None:
    if request.headers.get("origin") not in request.app.state.settings.allowed_origins:
        raise csrf_failed()
