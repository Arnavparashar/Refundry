"""Creates the login role the API uses, then applies the migrations. Runs as the owner."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import Connection, Engine

from refundry.core.config import Settings

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"


def alembic_config(connection: Connection, app_role: str) -> Config:
    config = Config()
    config.set_main_option("script_location", MIGRATIONS.as_posix())
    config.attributes.update(connection=connection, app_role=app_role)
    return config


def set_up_database(owner: Engine, settings: Settings) -> None:
    with owner.begin() as connection:
        _set_up_role(connection, settings)
        command.upgrade(alembic_config(connection, settings.db_app_user), "head")


def _set_up_role(connection: Connection, settings: Settings) -> None:
    raw = connection.connection.driver_connection
    assert raw is not None  # noqa: S101 - only for the type checker
    role = settings.db_app_user
    # Hashed on this side, so the server never sees or logs the password itself.
    password = raw.pgconn.encrypt_password(
        settings.db_app_password.get_secret_value().encode(), role.encode(), b"scram-sha-256"
    ).decode()
    exists = raw.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [role]).fetchone()
    raw.execute(
        sql.SQL(
            "{action} ROLE {role} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION "
            "NOBYPASSRLS PASSWORD {password}"
        ).format(
            action=sql.SQL("ALTER" if exists else "CREATE"),
            role=sql.Identifier(role),
            password=sql.Literal(password),
        )
    )
    database = sql.Identifier(settings.db_name)
    raw.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(database))
    raw.execute(
        sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(database, sql.Identifier(role))
    )
