from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Request, Response
from fastapi.routing import APIRoute


class _LenientRequest(Request):
    async def json(self) -> Any:
        try:
            return await super().json()
        except (ValueError, RecursionError):
            return await self.body()


class ApiRoute(APIRoute):
    """Checks sign-in, CSRF and role before reporting that a body is not JSON.

    FastAPI decodes the body before it runs any dependency. Handing it the raw bytes instead of an
    exception lets the dependencies run first. The bytes then fail validation like any wrong value.
    """

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            return await handler(_LenientRequest(request.scope, request.receive))

        return handle
