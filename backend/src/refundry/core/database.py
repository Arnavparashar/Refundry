"""The engine, the per-request transaction and helpers for table definitions."""

from collections.abc import Iterator
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import (
    URL,
    BigInteger,
    CheckConstraint,
    DateTime,
    Engine,
    MetaData,
    Text,
    create_engine,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
        }
    )
    type_annotation_map = {  # noqa: RUF012 - SQLAlchemy reads this name from the class
        str: Text,
        int: BigInteger,
        datetime: DateTime(timezone=True),
    }


def one_of(column: str, values: type[StrEnum]) -> CheckConstraint:
    allowed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=column)


def trimmed(column: str, shortest: int, longest: int) -> CheckConstraint:
    return CheckConstraint(
        f"{column} = btrim({column}) AND char_length({column}) BETWEEN {shortest} AND {longest}",
        name=column,
    )


def make_engine(url: URL) -> Engine:
    return create_engine(
        url,
        hide_parameters=True,
        pool_pre_ping=True,
        # Together as many connections as FastAPI has worker threads, so threads that wait for a
        # connection cannot starve the requests that hold one.
        pool_size=10,
        max_overflow=30,
        pool_timeout=5,
        connect_args={
            "connect_timeout": 3,
            "options": "-c timezone=UTC -c statement_timeout=10000",
        },
    )


def check_reachable(engine: Engine) -> None:
    """Raise SQLAlchemyError unless the database answers quickly."""
    with engine.begin() as connection:
        connection.execute(text("SET LOCAL statement_timeout = '2s'"))
        connection.execute(text("SELECT 1"))


def _transaction(request: Request) -> Iterator[Session]:
    sessions: sessionmaker[Session] = request.app.state.sessions
    with sessions.begin() as session:
        yield session


# With scope="function" the commit happens before the response is sent. The default scope commits
# after it, so a failed commit would already have been reported as a success.
Transaction = Annotated[Session, Depends(_transaction, scope="function")]
