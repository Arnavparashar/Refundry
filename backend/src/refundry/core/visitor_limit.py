"""Limits how much one visitor can ask for. Kept in memory, so correct for one process only."""

import math
from collections import Counter
from ipaddress import IPv6Address, ip_address

from starlette.types import ASGIApp, Receive, Scope, Send

from refundry.core.errors import AppError, ErrorCode, error_response

WINDOW_SECONDS = 60


class VisitorLimitMiddleware:
    """Counts each address's API requests by the minute. Changes have a lower limit of their own."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self._window = 0
        self._counts: Counter[tuple[str, str]] = Counter()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"].startswith("/api/"):
            wait = self._wait(scope)
            if wait:
                error = AppError(
                    ErrorCode.TOO_MANY_REQUESTS,
                    "Too many requests. Wait a minute and try again.",
                    headers={"Retry-After": str(wait)},
                )
                await error_response(error, scope["state"]["request_id"])(scope, receive, send)
                return
        await self.app(scope, receive, send)

    def _wait(self, scope: Scope) -> int:
        """Count the request. Return the seconds to wait if it is over a limit, or 0."""
        state = scope["app"].state
        now = state.clock.now().timestamp()
        window = int(now // WINDOW_SECONDS)
        if window != self._window:
            # Forgetting every address each minute also keeps the memory small.
            self._window = window
            self._counts.clear()

        visitor = visitor_key(scope["client"][0] if scope["client"] else "")
        limits = [("request", state.settings.visitor_requests_per_minute)]
        if scope["method"] not in ("GET", "HEAD"):
            limits.append(("change", state.settings.visitor_changes_per_minute))
        is_over = False
        for kind, limit in limits:
            self._counts[visitor, kind] += 1
            is_over = is_over or self._counts[visitor, kind] > limit
        return math.ceil((window + 1) * WINDOW_SECONDS - now) if is_over else 0


def visitor_key(address: str) -> str:
    """One connection usually owns a whole /64 of IPv6 addresses, so those count as one visitor."""
    try:
        parsed = ip_address(address)
    except ValueError:
        return address
    if isinstance(parsed, IPv6Address):
        if parsed.ipv4_mapped:
            return str(parsed.ipv4_mapped)
        return str(int(parsed) >> 64)
    return str(parsed)
