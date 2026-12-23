"""A separate test database and login role, made for the run and removed after it.

DB_HOST, DB_PORT, DB_OWNER_USER and DB_OWNER_PASSWORD come from the environment or .env, as they do
for `refundry.manage`. TEST_DB_NAME names the database. If it cannot be reached, the tests fail.
"""

import os
import secrets
from collections.abc import Callable, Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg import sql
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from refundry.core.config import DemoSettings, OwnerSettings, Settings
from refundry.core.database import Base, make_engine
from refundry.main import create_app
from refundry.seed import seed
from refundry.setup_database import set_up_database
from tests.clock import FakeClock

TEST_DB = os.environ.get("TEST_DB_NAME", "refundry_test")
TEST_ROLE = f"{TEST_DB}_app"
ORIGIN = "http://localhost:5173"
PASSWORDS = {"asha": "staff-pass", "meera": "staff-pass", "vikram": "approver-pass"}
DEMO = DemoSettings(
    demo_staff_password=SecretStr("staff-pass"), demo_approver_password=SecretStr("approver-pass")
)

type SignIn = Callable[[str], TestClient]


def _admin(statement: str, name: str) -> None:
    engine = create_engine(
        OwnerSettings(db_name="postgres").database_url, isolation_level="AUTOCOMMIT"
    )
    with engine.connect() as connection:
        raw = connection.connection.driver_connection
        assert raw is not None
        raw.execute(sql.SQL(statement).format(sql.Identifier(name)))
    engine.dispose()


@pytest.fixture(scope="session")
def new_database() -> Iterator[Callable[[str], Engine]]:
    """Makes an empty database, and drops it at the end."""
    engines: dict[str, Engine] = {}

    def make(name: str) -> Engine:
        assert name.startswith(TEST_DB)
        assert "test" in name
        _admin("DROP DATABASE IF EXISTS {} WITH (FORCE)", name)
        _admin("CREATE DATABASE {}", name)
        engines[name] = create_engine(OwnerSettings(db_name=name).database_url)
        return engines[name]

    yield make
    for name, engine in engines.items():
        engine.dispose()
        _admin("DROP DATABASE {} WITH (FORCE)", name)
    _admin("DROP ROLE IF EXISTS {}", TEST_ROLE)


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        db_name=TEST_DB,
        db_app_user=TEST_ROLE,
        db_app_password=SecretStr(secrets.token_urlsafe()),
        allowed_origins=frozenset({ORIGIN}),
        cookie_secure=True,
    )


@pytest.fixture(scope="session")
def _seeded(new_database: Callable[[str], Engine], settings: Settings) -> Engine:
    """Migrated and seeded once. A copy of each table is kept for resetting between tests."""
    owner = new_database(TEST_DB)
    set_up_database(owner, settings)
    with Session(owner) as db, db.begin():
        seed(db, DEMO)
    with owner.begin() as connection:
        connection.execute(text("CREATE SCHEMA fresh"))
        for name in Base.metadata.tables:
            connection.execute(text(f"CREATE TABLE fresh.{name} AS TABLE public.{name}"))
    return owner


@pytest.fixture
def owner(_seeded: Engine) -> Engine:
    """The owner's connection to a database holding only the simulated data."""
    tables = [table.name for table in Base.metadata.sorted_tables]
    with _seeded.begin() as connection:
        connection.execute(text("SET LOCAL synchronous_commit = off"))
        for name in reversed(tables):
            connection.execute(text(f"DELETE FROM {name}"))
        for name in tables:
            connection.execute(
                text(f"INSERT INTO {name} OVERRIDING SYSTEM VALUE TABLE fresh.{name}")
            )
        connection.execute(text("SELECT setval('case_reference_seq', 25)"))
    return _seeded


@pytest.fixture
def app_engine(owner: Engine, settings: Settings) -> Iterator[Engine]:
    """The API's own role."""
    engine = make_engine(settings.database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def app(owner: Engine, settings: Settings, clock: FakeClock) -> Iterator[FastAPI]:
    app = create_app(settings, clock)
    with TestClient(app):
        yield app


@pytest.fixture
def visitor(app: FastAPI) -> TestClient:
    """Signed out. HTTPS, because the session cookie is Secure."""
    return TestClient(app, base_url="https://testserver", headers={"Origin": ORIGIN})


@pytest.fixture
def sign_in(app: FastAPI) -> SignIn:
    def make(username: str) -> TestClient:
        client = TestClient(app, base_url="https://testserver", headers={"Origin": ORIGIN})
        response = client.post(
            "/api/v1/auth/login", json={"username": username, "password": PASSWORDS[username]}
        )
        assert response.status_code == 200
        client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
        return client

    return make


@pytest.fixture
def staff(sign_in: SignIn) -> TestClient:
    return sign_in("asha")
