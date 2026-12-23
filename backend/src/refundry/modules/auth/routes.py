from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status

from refundry.core.clock import CurrentClock
from refundry.core.database import Transaction
from refundry.core.errors import AppError, ErrorCode, error_responses
from refundry.core.routing import ApiRoute
from refundry.core.security import SESSION_COOKIE, check_origin
from refundry.modules.auth import service
from refundry.modules.auth.dependencies import SignedIn, SignedInChange
from refundry.modules.auth.schemas import DemoRequest, LoginRequest, SessionResponse
from refundry.modules.auth.service import CurrentSession

router = APIRouter(prefix="/auth", tags=["auth"], route_class=ApiRoute)


_SETS_COOKIE: dict[int | str, dict[str, Any]] = {
    200: {
        "headers": {
            "Set-Cookie": {
                "description": "The session cookie: Secure, HttpOnly, SameSite=Lax.",
                "required": True,
                "schema": {"type": "string"},
            }
        }
    },
}


@router.post(
    "/login",
    operation_id="login",
    summary="Sign in",
    description="Sets the session cookie. The Origin header must be this app's own.",
    dependencies=[Depends(check_origin)],
    responses={
        **_SETS_COOKIE,
        **error_responses(
            ErrorCode.INVALID_CREDENTIALS,
            ErrorCode.CSRF_FAILED,
            ErrorCode.VALIDATION_FAILED,
            ErrorCode.TOO_MANY_ATTEMPTS,
            ErrorCode.TOO_MANY_REQUESTS,
        ),
    },
)
def login(
    body: LoginRequest, request: Request, response: Response, db: Transaction, clock: CurrentClock
) -> SessionResponse:
    address = request.client.host if request.client else ""
    token, session = service.login(db, request.app.state.login_limiter, clock.now(), body, address)
    return _start(request, response, token, session)


@router.post(
    "/demo",
    operation_id="enterDemo",
    summary="Enter the demo",
    description="Starts a session with no password, as the first user with the role. It replaces "
    "the session the caller had. 404 unless DEMO_ACCESS is on. The Origin header must be this "
    "app's own.",
    dependencies=[Depends(check_origin)],
    responses={
        **_SETS_COOKIE,
        **error_responses(ErrorCode.CSRF_FAILED, ErrorCode.NOT_FOUND, ErrorCode.VALIDATION_FAILED),
    },
)
def enter_demo(
    body: DemoRequest, request: Request, response: Response, db: Transaction, clock: CurrentClock
) -> SessionResponse:
    if not request.app.state.settings.demo_access:
        raise AppError(ErrorCode.NOT_FOUND, "The demo is not open.")
    old_token = request.cookies.get(SESSION_COOKIE)
    token, session = service.enter_demo(db, clock.now(), body.role, old_token)
    return _start(request, response, token, session)


def _start(
    request: Request, response: Response, token: str, session: CurrentSession
) -> SessionResponse:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(service.SESSION_LIFETIME.total_seconds()),
        path="/",
        secure=request.app.state.settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return SessionResponse(user=session.user, csrf_token=session.csrf_token)


@router.post(
    "/logout",
    operation_id="logout",
    summary="Sign out",
    description="Ends the session and clears the cookie.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(ErrorCode.NOT_AUTHENTICATED, ErrorCode.CSRF_FAILED),
)
def logout(request: Request, response: Response, db: Transaction, session: SignedInChange) -> None:
    service.logout(db, session)
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        secure=request.app.state.settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


@router.get(
    "/me",
    operation_id="getSession",
    summary="Get the signed-in user",
    responses=error_responses(ErrorCode.NOT_AUTHENTICATED),
)
def get_session(session: SignedIn) -> SessionResponse:
    return SessionResponse(user=session.user, csrf_token=session.csrf_token)
