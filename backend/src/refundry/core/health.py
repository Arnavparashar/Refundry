from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from refundry.core.errors import ErrorCode, error_responses, not_implemented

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
def health_ready() -> HealthResponse:
    not_implemented()
