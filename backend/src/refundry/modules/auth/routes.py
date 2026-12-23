from fastapi import APIRouter, status

from refundry.core.errors import ErrorCode, error_responses, not_implemented
from refundry.core.security import CSRF, SIGNED_IN
from refundry.modules.auth.schemas import LoginRequest, SessionResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    operation_id="login",
    summary="Sign in",
    description="Sets the session cookie. The Origin header must be this app's own.",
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
def login(body: LoginRequest) -> SessionResponse:
    not_implemented()


@router.post(
    "/logout",
    operation_id="logout",
    summary="Sign out",
    description="Ends the session and clears the cookie.",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[SIGNED_IN, CSRF],
    responses=error_responses(ErrorCode.NOT_AUTHENTICATED, ErrorCode.CSRF_FAILED),
)
def logout() -> None:
    not_implemented()


@router.get(
    "/me",
    operation_id="getSession",
    summary="Get the signed-in user",
    dependencies=[SIGNED_IN],
    responses=error_responses(ErrorCode.NOT_AUTHENTICATED),
)
def get_session() -> SessionResponse:
    not_implemented()
