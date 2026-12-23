from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from sqlalchemy.orm import sessionmaker

from refundry.core import health
from refundry.core.clock import Clock, SystemClock
from refundry.core.concurrency import RequestLimitMiddleware
from refundry.core.config import Settings
from refundry.core.database import MAX_CONNECTIONS, make_engine
from refundry.core.errors import ErrorCode, error_responses, install_error_handlers
from refundry.core.logging import configure_logging
from refundry.core.proxy import ProxyKeyMiddleware
from refundry.core.request_id import RequestIdMiddleware
from refundry.core.visitor_limit import VisitorLimitMiddleware
from refundry.modules.auth import routes as auth
from refundry.modules.auth.limiter import LoginLimiter
from refundry.modules.cases import routes as cases
from refundry.modules.cases.service import linked_case_lookup
from refundry.modules.payments import routes as payments


def create_app(settings: Settings | None = None, clock: Clock | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Settings are read here, not on import, so writing openapi.json needs none.
        configure_logging()
        app.state.settings = settings or Settings()
        app.state.engine = make_engine(app.state.settings.database_url)
        app.state.sessions = sessionmaker(app.state.engine)
        try:
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(
        lifespan=lifespan,
        title="Refundry API",
        version="0.1.0",
        description="Refund desk for UPI payments that were debited but never arrived. "
        "All data is simulated. Every response has an X-Request-ID header.",
        # The committed openapi.json is the contract, so nothing is served to signed-out callers.
        openapi_url=None,
        # A redirect would be an answer outside the standard error shape.
        redirect_slashes=False,
    )
    app.state.clock = clock or SystemClock()
    app.state.login_limiter = LoginLimiter(app.state.clock)
    # `payments` must not import `cases`, so the lookup it needs is connected here.
    app.state.linked_case_lookup = linked_case_lookup

    # One connection each, so a request never waits for one. Added first, so it runs last.
    app.add_middleware(RequestLimitMiddleware, limit=MAX_CONNECTIONS)
    app.add_middleware(VisitorLimitMiddleware)
    app.add_middleware(ProxyKeyMiddleware)
    app.add_middleware(RequestIdMiddleware)
    install_error_handlers(app)

    v1 = APIRouter(
        prefix="/api/v1",
        responses=error_responses(ErrorCode.TOO_MANY_REQUESTS, ErrorCode.INTERNAL_ERROR),
    )
    v1.include_router(auth.router)
    v1.include_router(cases.router)
    v1.include_router(payments.router)
    app.include_router(v1)
    app.include_router(health.router)
    return app


app = create_app()
