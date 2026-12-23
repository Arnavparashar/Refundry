from fastapi import APIRouter, FastAPI

from refundry.core import health
from refundry.core.errors import ErrorCode, error_responses, install_error_handlers
from refundry.core.request_id import RequestIdMiddleware
from refundry.modules.auth import routes as auth
from refundry.modules.cases import routes as cases
from refundry.modules.payments import routes as payments


def create_app() -> FastAPI:
    app = FastAPI(
        title="Refundry API",
        version="0.1.0",
        description="Refund desk for UPI payments that were debited but never arrived. "
        "All data is simulated. Every response has an X-Request-ID header.",
        # The committed openapi.json is the contract, so nothing is served to signed-out callers.
        openapi_url=None,
        # A redirect would be an answer outside the standard error shape.
        redirect_slashes=False,
    )
    app.add_middleware(RequestIdMiddleware)
    install_error_handlers(app)

    v1 = APIRouter(prefix="/api/v1", responses=error_responses(ErrorCode.INTERNAL_ERROR))
    v1.include_router(auth.router)
    v1.include_router(cases.router)
    v1.include_router(payments.router)
    app.include_router(v1)
    app.include_router(health.router)
    return app


app = create_app()
