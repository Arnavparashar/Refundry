from psycopg import sql
from sqlalchemy import create_engine

from refundry.core.config import OwnerSettings


def admin(statement: str, name: str) -> None:
    """Run a statement about one database or role, as the owner."""
    engine = create_engine(
        OwnerSettings(db_name="postgres").database_url, isolation_level="AUTOCOMMIT"
    )
    with engine.connect() as connection:
        raw = connection.connection.driver_connection
        assert raw is not None
        raw.execute(sql.SQL(statement).format(sql.Identifier(name)))
    engine.dispose()
