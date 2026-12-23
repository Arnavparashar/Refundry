"""The API on a fresh database, for the browser tests: `python -m tests.e2e_server`."""

import secrets

import uvicorn
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from refundry.core.config import DemoSettings, OwnerSettings, Settings
from refundry.main import create_app
from refundry.seed import seed
from refundry.setup_database import set_up_database
from tests.databases import admin

DATABASE = "refundry_e2e"


def main() -> None:
    admin("DROP DATABASE IF EXISTS {} WITH (FORCE)", DATABASE)
    admin("CREATE DATABASE {}", DATABASE)
    settings = Settings(
        db_name=DATABASE,
        db_app_user=f"{DATABASE}_app",
        db_app_password=SecretStr(secrets.token_urlsafe()),
        demo_access=True,
        # Every browser test comes from the same address.
        visitor_requests_per_minute=10_000,
        visitor_changes_per_minute=10_000,
    )
    owner = create_engine(OwnerSettings(db_name=DATABASE).database_url)
    set_up_database(owner, settings)
    with Session(owner) as db, db.begin():
        seed(
            db,
            DemoSettings(
                demo_staff_password=SecretStr("staff-pass"),
                demo_approver_password=SecretStr("approver-pass"),
            ),
        )
    owner.dispose()
    uvicorn.run(create_app(settings), port=8100, proxy_headers=False)


if __name__ == "__main__":
    main()
