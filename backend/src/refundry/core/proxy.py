"""For a server anyone can reach directly: answers only the web server in front of it."""

import hmac

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from refundry.core.errors import AppError, ErrorCode, error_response

# The host's own health check cannot send a key.
OPEN_PATH = "/health/live"


class ProxyKeyMiddleware:
    """With PROXY_KEY set, refuses requests without it, and trusts the address sent with it.

    Without this, a direct request could name any address and so avoid the visitor and login limits.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"] != OPEN_PATH:
            key = scope["app"].state.settings.proxy_key
            if key:
                headers = Headers(scope=scope)
                sent = headers.get("x-proxy-key", "")
                if not hmac.compare_digest(sent.encode(), key.get_secret_value().encode()):
                    error = AppError(ErrorCode.FORBIDDEN, "Use the Refundry website instead.")
                    response = error_response(error, scope["state"]["request_id"])
                    await response(scope, receive, send)
                    return
                scope["client"] = (headers.get("x-visitor-address", ""), 0)
        await self.app(scope, receive, send)
