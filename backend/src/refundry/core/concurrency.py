import asyncio

from starlette.types import ASGIApp, Receive, Scope, Send


class RequestLimitMiddleware:
    """Lets a fixed number of requests run at once. The rest wait their turn.

    A request takes a database connection, then needs a worker thread for each later step. Without
    a limit, new requests can fill every thread while waiting for a connection, and the requests
    that hold the connections cannot finish.
    """

    def __init__(self, app: ASGIApp, limit: int) -> None:
        self.app = app
        self._slots = asyncio.Semaphore(limit)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        async with self._slots:
            await self.app(scope, receive, send)
