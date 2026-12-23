from fastapi import APIRouter, Depends, Request, Response, status

from refundry.core.clock import CurrentClock
from refundry.core.database import Transaction
from refundry.core.errors import ErrorCode, error_responses
from refundry.core.routing import ApiRoute
from refundry.core.security import SESSION_COOKIE, check_origin
from refundry.modules.auth import service
from refundry.modules.auth.dependencies import SignedIn, SignedInChange
from refundry.modules.auth.schemas import LoginRequest, SessionResponse

router = APIRouter(prefix="/auth", tags=["auth"], route_class=ApiRoute)


@router.post(
    "/login",
    operation_id="login",
    summary="Sign in",
    description="Sets the session cookie. The Origin header must be this app's own.",
    dependencies=[Depends(check_origin)],
    responses={
        200: {
            "headers": {
                "Set-Cookie": {
                    "description": "The session cookie: Secure, HttpOnly, SameSite=Lax.",
                    "required": True,
                    "schema": {"type": "string"},
                }
            }
        },
        **error_responses(
            ErrorCode.INVALID_CREDENTIALS,
            ErrorCode.CSRF_FAILED,
            ErrorCode.VALIDATION_FAILED,
            ErrorCode.TOO_MANY_ATTEMPTS,
        ),
    },
)
def login(
    body: LoginRequest, request: Request, response: Response, db: Transaction, clock: CurrentClock
) -> SessionResponse:
    address = request.client.host if request.client else ""
    token, session = service.login(db, request.app.state.login_limiter, clock.now(), body, address)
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
