"""Gives each request an ID and a log line, and turns unhandled exceptions into the standard
error.
"""

import logging
import time
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, Request
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from refundry.core.errors import error_response, internal_error
from refundry.core.logging import describe_exception

logger = logging.getLogger(__name__)


class RequestIdMiddleware:
    """Handles exceptions itself because Starlette's own 500 page is sent outside all middleware,
    where it would miss the X-Request-ID header.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid4())
        scope.setdefault("state", {})["request_id"] = request_id
        status: int | None = None
        began = time.perf_counter()

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception as exc:
            logger.error(
                "Unhandled exception",
                extra={"fields": {"request_id": request_id, **describe_exception(exc)}},
            )
            if status is not None:
                raise
            await error_response(internal_error(), request_id)(scope, receive, send_with_id)
        finally:
            # The route's template, never the address itself: that holds IDs and search text.
            route = getattr(scope.get("route"), "path", None)
            logger.info(
                "Request",
                extra={
                    "fields": {
                        "request_id": request_id,
                        "method": scope["method"],
                        "route": route,
                        "status": status,
                        "duration_ms": round((time.perf_counter() - began) * 1000, 1),
                    }
                },
            )


def _get_request_id(request: Request) -> str:
    request_id: str = request.state.request_id
    return request_id


RequestId = Annotated[str, Depends(_get_request_id)]
