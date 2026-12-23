import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import psycopg.errors
import pytest
from alembic import command
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.orm import Session

from refundry.core.config import DemoSettings, OwnerSettings, Settings
from refundry.core.database import Base, make_engine
from refundry.reset import reset
from refundry.seed import seed
from refundry.setup_database import alembic_config, set_up_database
from tests.clock import FakeClock
from tests.databases import admin
from tests.integration.conftest import DEMO, TEST_DB
from tests.integration.helpers import CASES, ok, open_case


def _schema(connection: Connection) -> set[tuple[str, str, str]]:
    """Every column, constraint and index, as PostgreSQL describes them."""
    rows = connection.execute(
        text("""
            SELECT table_name, column_name,
                   concat_ws(' ', data_type, is_nullable, column_default, identity_generation)
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name <> 'alembic_version'
            UNION ALL
            SELECT conrelid::regclass::text, conname, pg_get_constraintdef(oid)
            FROM pg_constraint
            WHERE connamespace = 'public'::regnamespace
              AND conrelid <> coalesce(to_regclass('alembic_version'), 0)
            UNION ALL
            SELECT tablename, indexname, indexdef FROM pg_indexes
            WHERE schemaname = 'public' AND tablename <> 'alembic_version'
        """)
    )
    return {(row[0], row[1], row[2]) for row in rows}


def test_migrations_match_the_models(
    new_database: Callable[[str], Engine], settings: Settings, owner: Engine
) -> None:
    with owner.begin() as connection:
        command.check(alembic_config(connection, settings.db_app_user))
        migrated = _schema(connection)
    # `alembic check` ignores check constraints, so compare those with a database made from models.
    with new_database(f"{TEST_DB}_models").begin() as connection:
        Base.metadata.create_all(connection)
        assert migrated == _schema(connection)


def test_setup_on_an_empty_database_down_and_again(
    new_database: Callable[[str], Engine], settings: Settings
) -> None:
    name = f"{TEST_DB}_empty"
    engine = new_database(name)
    empty = settings.model_copy(update={"db_name": name})
    set_up_database(engine, empty)
    set_up_database(engine, empty)
    with engine.begin() as connection:
        assert {row[0] for row in _schema(connection)} == set(Base.metadata.tables)
        command.downgrade(alembic_config(connection, settings.db_app_user), "base")
        assert _schema(connection) == set()


def test_setup_and_reset_as_the_owner_a_managed_database_gives(
    new_database: Callable[[str], Engine], settings: Settings
) -> None:
    """That owner may create roles but is no superuser, and must send plain passwords."""
    name = f"{TEST_DB}_managed"
    host_owner, app_role = f"{name}_owner", f"{name}_app"
    new_database(name).dispose()
    admin("DROP ROLE IF EXISTS {}", app_role)
    admin("DROP ROLE IF EXISTS {}", host_owner)
    password = SecretStr(secrets.token_hex())
    admin(f"CREATE ROLE {{}} LOGIN CREATEROLE PASSWORD '{password.get_secret_value()}'", host_owner)
    admin(f"ALTER DATABASE {name} OWNER TO {{}}", host_owner)
    owner = create_engine(
        OwnerSettings(
            db_name=name, db_owner_user=host_owner, db_owner_password=password
        ).database_url
    )
    managed = settings.model_copy(
        update={"db_name": name, "db_app_user": app_role, "db_hash_app_password": False}
    )
    try:
        for _ in range(2):  # The nightly job sets up and resets every time.
            set_up_database(owner, managed)
            with Session(owner) as db, db.begin():
                reset(db, OPEN_DEMO, FakeClock().now())
        app = make_engine(managed.database_url)
        with app.connect() as connection:
            assert connection.scalar(text("SELECT count(*) FROM cases")) == 25
        _refused(app, "DELETE FROM case_events")
        app.dispose()
    finally:
        owner.dispose()
        admin("DROP DATABASE {} WITH (FORCE)", name)
        admin("DROP ROLE IF EXISTS {}", app_role)
        admin("DROP ROLE IF EXISTS {}", host_owner)
        admin("CREATE DATABASE {}", name)  # The fixture drops it at the end.


def _refused(engine: Engine, statement: str) -> None:
    with pytest.raises(ProgrammingError) as error, engine.begin() as connection:
        connection.execute(text(statement))
    assert isinstance(error.value.orig, psycopg.errors.InsufficientPrivilege)


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE case_events SET request_id = 'x'",
        "DELETE FROM case_events",
        "TRUNCATE case_events",
        "DELETE FROM cases",
        "UPDATE cases SET complaint = 'something else'",
        "UPDATE payments SET amount_paise = 1",
        "DELETE FROM payment_events",
        "UPDATE users SET role = 'STAFF'",
        "UPDATE sessions SET expires_at = now()",
        "CREATE TABLE mine ()",
        "CREATE TEMP TABLE mine ()",
        "CREATE SCHEMA mine",
        "ALTER TABLE case_events DISABLE TRIGGER ALL",
        "SELECT * FROM alembic_version",
    ],
)
def test_the_api_role_is_refused(app_engine: Engine, statement: str) -> None:
    _refused(app_engine, statement)


def test_the_api_role_owns_nothing_and_has_no_special_rights(app_engine: Engine) -> None:
    with app_engine.connect() as connection:
        role = connection.execute(
            text("""
                SELECT rolsuper, rolcreaterole, rolcreatedb, rolreplication, rolbypassrls,
                       EXISTS (SELECT FROM pg_class WHERE relowner = r.oid),
                       EXISTS (SELECT FROM pg_auth_members WHERE member = r.oid)
                FROM pg_roles r WHERE rolname = current_user
            """)
        ).one()
    assert not any(role)


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        ("UPDATE payments SET amount_paise = 0", "ck_payments_amount_paise"),
        ("UPDATE payments SET reference = '12345678901'", "ck_payments_reference"),
        ("UPDATE payment_events SET outcome = 'SUCCEEDED', kind = 'DEBIT'",
         "uq_payment_events_one_success"),
        ("UPDATE cases SET status = 'OPEN'", "ck_cases_status"),
        ("UPDATE cases SET assignee_id = NULL", "ck_cases_investigating_assignee"),
        ("UPDATE cases SET customer_name = ' ' || customer_name", "ck_cases_customer_name"),
        ("UPDATE cases SET payment_id = (SELECT id FROM payments LIMIT 1)", "uq_cases_payment_id"),
        ("UPDATE users SET role = 'ADMIN'", "ck_users_role"),
    ],
)  # fmt: skip
def test_the_database_refuses_bad_rows(owner: Engine, statement: str, constraint: str) -> None:
    with pytest.raises(IntegrityError) as error, owner.begin() as connection:
        connection.execute(text(statement))
    assert isinstance(error.value.orig, psycopg.Error)
    assert error.value.orig.diag.constraint_name == constraint


def _all_rows(engine: Engine) -> dict[str, list[tuple[object, ...]]]:
    with engine.connect() as connection:
        rows = {
            name: [tuple(row) for row in connection.execute(text(f"SELECT * FROM {name}"))]
            for name in Base.metadata.tables
        }
        rows["sequence"] = [
            tuple(row)
            for row in connection.execute(text("SELECT last_value FROM case_reference_seq"))
        ]
    return rows


def test_seeding_twice_changes_nothing(owner: Engine) -> None:
    before = _all_rows(owner)
    assert (len(before["cases"]), len(before["payments"]), len(before["users"])) == (25, 25, 3)
    with Session(owner) as db, db.begin():
        seed(db, DEMO)
    assert _all_rows(owner) == before


def test_seeded_history_matches_each_case(owner: Engine) -> None:
    with owner.connect() as connection:
        wrong = connection.execute(
            text("""
                SELECT c.reference
                FROM cases c
                LEFT JOIN payments p ON p.id = c.payment_id
                JOIN LATERAL (
                    SELECT array_agg(kind ORDER BY position) AS kinds,
                           array_agg(occurred_at ORDER BY position) AS times,
                           array_agg(occurred_at ORDER BY occurred_at) AS sorted_times,
                           max(details ->> 'payment_reference') AS linked,
                           max(actor_id::text) FILTER (WHERE kind = 'INVESTIGATION_STARTED')
                               AS starter
                    FROM case_events WHERE case_id = c.id
                ) e ON true
                WHERE e.kinds[1] IS DISTINCT FROM 'CASE_CREATED'
                   OR e.times <> e.sorted_times
                   OR e.times[1] <> c.created_at
                   OR e.sorted_times[array_length(e.sorted_times, 1)] <> c.updated_at
                   OR e.linked IS DISTINCT FROM p.reference
                   OR e.starter IS DISTINCT FROM c.assignee_id::text
                   OR (e.starter IS NOT NULL) <> (c.status = 'INVESTIGATING')
                   OR c.status NOT IN ('NEW', 'INVESTIGATING')
                   OR c.created_at < p.paid_at
            """)
        ).all()
        complaint = connection.execute(
            text("""
                SELECT p.payment_type, p.amount_paise,
                       to_char(p.paid_at AT TIME ZONE 'Asia/Kolkata', 'FMDay YYYY-MM-DD')
                FROM cases c JOIN payments p ON p.id = c.payment_id
                WHERE c.complaint =
                    'Paid ₹2,400 to the shop on Monday, money gone, shop says not received.'
            """)
        ).one()
    assert wrong == []
    assert tuple(complaint) == ("MERCHANT", 240000, "Monday 2026-12-21")


@pytest.mark.parametrize("password", ["", "  ", "change-me-staff"])
def test_seed_refuses_an_unset_password(owner: Engine, password: str) -> None:
    demo = DemoSettings(
        demo_staff_password=SecretStr(password), demo_approver_password=SecretStr("x")
    )
    with Session(owner) as db, pytest.raises(SystemExit, match="DEMO_STAFF_PASSWORD"):
        seed(db, demo)


OPEN_DEMO = DEMO.model_copy(update={"demo_access": True})


def test_reset_restores_the_simulated_data_and_keeps_sessions(
    owner: Engine, staff: TestClient
) -> None:
    before = _all_rows(owner)
    for _ in range(2):
        case = open_case(staff)
        ok(staff.post(f"{CASES}/{case['id']}/start"))
        with Session(owner) as db, db.begin():
            reset(db, OPEN_DEMO, FakeClock().now())
        after = _all_rows(owner)
        assert after.keys() == before.keys()
        for table in after:
            # History rows get a new random ID each time.
            skipped = 1 if table == "case_events" else 0
            rows = [
                sorted((row[skipped:] for row in all_[table]), key=str) for all_ in (after, before)
            ]
            assert rows[0] == rows[1], table
    assert ok(staff.get(CASES))["total"] == 25


def test_reset_refuses_a_database_that_is_not_a_demo(owner: Engine) -> None:
    before = _all_rows(owner)
    with pytest.raises(SystemExit, match="DEMO_ACCESS"), Session(owner) as db, db.begin():
        reset(db, DEMO.model_copy(update={"demo_access": False}), FakeClock().now())
    assert _all_rows(owner) == before


def test_a_failed_reset_changes_nothing(owner: Engine) -> None:
    before = _all_rows(owner)
    unset = OPEN_DEMO.model_copy(update={"demo_staff_password": SecretStr("")})
    with pytest.raises(SystemExit), Session(owner) as db, db.begin():
        reset(db, unset, FakeClock().now())
    assert _all_rows(owner) == before


def test_a_later_reset_moves_every_time_by_the_same_whole_weeks(owner: Engine) -> None:
    times = text("""
        SELECT 'case ' || reference, created_at FROM cases
        UNION ALL SELECT 'changed ' || reference, updated_at FROM cases
        UNION ALL SELECT 'paid ' || reference, paid_at FROM payments
        UNION ALL SELECT 'event ' || id, occurred_at FROM payment_events
        UNION ALL SELECT 'history ' || case_id || kind, occurred_at FROM case_events
    """)

    def all_times() -> dict[str, datetime]:
        with owner.connect() as connection:
            return {row[0]: row[1] for row in connection.execute(times)}

    before = all_times()
    now = datetime(2027, 6, 1, 21, 30, tzinfo=UTC)
    with Session(owner) as db, db.begin():
        reset(db, OPEN_DEMO, now)
    after = all_times()
    assert {after[name] - before[name] for name in before} == {timedelta(weeks=23)}
    newest = max(after.values())
    assert now - timedelta(weeks=1) < newest <= now
