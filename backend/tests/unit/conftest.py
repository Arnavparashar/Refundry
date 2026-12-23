from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.orm import sessionmaker

from refundry.core.config import Settings
from refundry.main import create_app
from refundry.modules.auth.dependencies import signed_in
from refundry.modules.auth.schemas import Role, SessionUser
from refundry.modules.auth.service import CurrentSession

ORIGIN = "http://localhost:5173"


@pytest.fixture
def app() -> FastAPI:
    """Signed in as staff and without a database, for requests that never reach one."""
    app = create_app()
    app.state.settings = Settings(
        db_app_password=SecretStr("unused"), allowed_origins=frozenset({ORIGIN})
    )
    app.state.sessions = sessionmaker()
    user = SessionUser(id=uuid4(), username="asha", display_name="Asha Rao", role=Role.STAFF)
    app.dependency_overrides[signed_in] = lambda: CurrentSession(uuid4(), user, "csrf")
    return app


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app, headers={"Origin": ORIGIN, "X-CSRF-Token": "csrf"})
