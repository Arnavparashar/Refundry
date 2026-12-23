"""Gives each request an ID and turns unhandled exceptions into the standard error."""

import logging
import traceback
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from refundry.core.errors import error_response, internal_error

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
        started = False

        async def send_with_id(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception as exc:
            # The exception's text can hold submitted data, so only its type and stack are logged.
            logger.error(
                "Unhandled %s in request %s\n%s",
                type(exc).__name__,
                request_id,
                "".join(traceback.format_tb(exc.__traceback__)),
            )
            if started:
                raise
            await error_response(internal_error(), request_id)(scope, receive, send_with_id)
