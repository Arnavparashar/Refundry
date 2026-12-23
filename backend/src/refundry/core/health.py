from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from refundry.core.database import check_reachable
from refundry.core.errors import AppError, ErrorCode, error_responses

router = APIRouter(prefix="/health", tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"]


@router.get("/live", operation_id="healthLive", summary="Check that the process is running")
def health_live() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get(
    "/ready",
    operation_id="healthReady",
    summary="Check that the API can serve requests",
    responses=error_responses(ErrorCode.NOT_READY),
)
def health_ready(request: Request) -> HealthResponse:
    try:
        check_reachable(request.app.state.engine)
    except SQLAlchemyError as exc:
        raise AppError(ErrorCode.NOT_READY, "The database is not available.") from exc
    return HealthResponse(status="ok")
