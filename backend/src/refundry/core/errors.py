"""The one error shape, and the handlers that make every failure use it."""

from collections.abc import Mapping, Sequence
from enum import StrEnum
from http import HTTPStatus
from typing import Any, NoReturn

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException

from refundry.core.schemas import STAFF_MESSAGE


class ErrorCode(StrEnum):
    NOT_AUTHENTICATED = "NOT_AUTHENTICATED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    FORBIDDEN = "FORBIDDEN"
    CSRF_FAILED = "CSRF_FAILED"
    CASE_NOT_FOUND = "CASE_NOT_FOUND"
    PAYMENT_NOT_FOUND = "PAYMENT_NOT_FOUND"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    INVALID_TRANSITION = "INVALID_TRANSITION"
    PAYMENT_ALREADY_LINKED = "PAYMENT_ALREADY_LINKED"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    TOO_MANY_ATTEMPTS = "TOO_MANY_ATTEMPTS"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    NOT_READY = "NOT_READY"


STATUS: Mapping[ErrorCode, HTTPStatus] = {
    ErrorCode.NOT_AUTHENTICATED: HTTPStatus.UNAUTHORIZED,
    ErrorCode.INVALID_CREDENTIALS: HTTPStatus.UNAUTHORIZED,
    ErrorCode.FORBIDDEN: HTTPStatus.FORBIDDEN,
    ErrorCode.CSRF_FAILED: HTTPStatus.FORBIDDEN,
    ErrorCode.CASE_NOT_FOUND: HTTPStatus.NOT_FOUND,
    ErrorCode.PAYMENT_NOT_FOUND: HTTPStatus.NOT_FOUND,
    ErrorCode.NOT_FOUND: HTTPStatus.NOT_FOUND,
    ErrorCode.METHOD_NOT_ALLOWED: HTTPStatus.METHOD_NOT_ALLOWED,
    ErrorCode.INVALID_TRANSITION: HTTPStatus.CONFLICT,
    ErrorCode.PAYMENT_ALREADY_LINKED: HTTPStatus.CONFLICT,
    ErrorCode.VALIDATION_FAILED: HTTPStatus.UNPROCESSABLE_ENTITY,
    ErrorCode.TOO_MANY_ATTEMPTS: HTTPStatus.TOO_MANY_REQUESTS,
    ErrorCode.INTERNAL_ERROR: HTTPStatus.INTERNAL_SERVER_ERROR,
    ErrorCode.NOT_IMPLEMENTED: HTTPStatus.NOT_IMPLEMENTED,
    ErrorCode.NOT_READY: HTTPStatus.SERVICE_UNAVAILABLE,
}


class FieldError(BaseModel):
    field: str
    message: str


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str = Field(description="Written for staff, safe to show.")
    request_id: str
    fields: list[FieldError] = Field(
        description="Problems with named fields. Empty unless the code is VALIDATION_FAILED."
    )


class ErrorResponse(BaseModel):
    error: ErrorDetail


class AppError(Exception):
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        *,
        fields: Sequence[FieldError] = (),
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.fields = list(fields)
        self.headers = headers


def not_implemented() -> NoReturn:
    raise AppError(ErrorCode.NOT_IMPLEMENTED, "This part of the API is not built yet.")


def error_responses(*codes: ErrorCode) -> dict[int | str, dict[str, Any]]:
    """Document the errors a route can return, for its `responses` argument."""
    by_status: dict[int, list[str]] = {}
    for code in codes:
        by_status.setdefault(STATUS[code].value, []).append(code.value)
    responses: dict[int | str, dict[str, Any]] = {
        status: {"model": ErrorResponse, "description": ", ".join(names)}
        for status, names in by_status.items()
    }
    if ErrorCode.TOO_MANY_ATTEMPTS in codes:
        responses[STATUS[ErrorCode.TOO_MANY_ATTEMPTS].value]["headers"] = {
            "Retry-After": {
                "description": "Seconds to wait before trying again.",
                "required": True,
                "schema": {"type": "integer"},
            }
        }
    return responses


def error_response(error: AppError, request_id: str) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorDetail(
            code=error.code, message=error.message, request_id=request_id, fields=error.fields
        )
    )
    return JSONResponse(
        body.model_dump(mode="json"), status_code=STATUS[error.code], headers=error.headers
    )


def internal_error() -> AppError:
    return AppError(ErrorCode.INTERNAL_ERROR, "Something went wrong. Try again in a moment.")


_MESSAGES = {
    "missing": "This is required.",
    "string_type": "Enter text.",
    "string_unicode": "Remove the unsupported characters.",
    "string_too_short": "Enter at least {min_length} characters.",
    "string_too_long": "Enter no more than {max_length} characters.",
    "int_type": "Enter a whole number.",
    "int_parsing": "Enter a whole number.",
    "int_from_float": "Enter a whole number.",
    "int_parsing_size": "This number is too large.",
    "greater_than": "Must be more than {gt}.",
    "greater_than_equal": "Must be at least {ge}.",
    "less_than_equal": "Must be no more than {le}.",
    "enum": "Choose one of: {expected}.",
    "uuid_type": "This ID is not valid.",
    "uuid_parsing": "This ID is not valid.",
    "date_type": "Enter a date as YYYY-MM-DD.",
    "date_parsing": "Enter a date as YYYY-MM-DD.",
    "date_from_datetime_parsing": "Enter a date as YYYY-MM-DD.",
    "date_from_datetime_inexact": "Enter a date as YYYY-MM-DD.",
    "json_invalid": "The request is not valid JSON.",
    "extra_forbidden": "The request has a field that is not allowed.",
}


def _staff_message(error: Mapping[str, Any]) -> str:
    """Pydantic's own text is not used, because it can quote what was submitted."""
    kind: str = error["type"]
    context: Mapping[str, Any] = error.get("ctx") or {}
    if kind == STAFF_MESSAGE:
        return str(error["msg"])
    if kind == "string_too_short" and context["min_length"] == 1:
        return _MESSAGES["missing"]
    return _MESSAGES.get(kind, "This value is not valid.").format_map(context)


def validation_error(errors: Sequence[Mapping[str, Any]]) -> AppError:
    fields: list[FieldError] = []
    general: list[str] = []
    for error in errors:
        location = error["loc"]
        # An unknown field's name is submitted input, so it is not repeated.
        named = len(location) > 1 and isinstance(location[1], str)
        if named and error["type"] != "extra_forbidden":
            fields.append(FieldError(field=location[1], message=_staff_message(error)))
        elif len(location) == 1 and error["type"] == "missing":
            general.append("The request has no content.")
        else:
            general.append(_staff_message(error))
    message = " ".join(dict.fromkeys(general)) or "Some details are missing or not valid."
    return AppError(ErrorCode.VALIDATION_FAILED, message, fields=fields)


def _from_http_exception(exc: HTTPException) -> AppError:
    if exc.status_code == HTTPStatus.NOT_FOUND:
        return AppError(ErrorCode.NOT_FOUND, "Nothing was found at this address.")
    if exc.status_code == HTTPStatus.METHOD_NOT_ALLOWED:
        return AppError(
            ErrorCode.METHOD_NOT_ALLOWED,
            "This address does not support that action.",
            headers=exc.headers,
        )
    if exc.status_code == HTTPStatus.BAD_REQUEST:
        # FastAPI raises this when it cannot decode the body.
        return AppError(ErrorCode.VALIDATION_FAILED, "The request could not be read.")
    return internal_error()


def install_error_handlers(app: FastAPI) -> None:
    """Unhandled exceptions are caught in RequestIdMiddleware, not here."""

    @app.exception_handler(AppError)
    def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_response(exc, request.state.request_id)

    @app.exception_handler(RequestValidationError)
    def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return error_response(validation_error(exc.errors()), request.state.request_id)

    @app.exception_handler(HTTPException)
    def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        return error_response(_from_http_exception(exc), request.state.request_id)
