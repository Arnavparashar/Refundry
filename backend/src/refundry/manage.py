"""Developer commands: `python -m refundry.manage <command>`."""

import argparse
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from refundry.core.clock import SystemClock
from refundry.core.config import DemoSettings, OwnerSettings, Settings
from refundry.core.logging import configure_logging
from refundry.core.openapi import render_schema
from refundry.main import create_app
from refundry.reset import reset, reset_every_night
from refundry.seed import seed
from refundry.setup_database import set_up_database

OPENAPI_FILE = Path(__file__).resolve().parents[2] / "openapi.json"


def write_openapi() -> None:
    OPENAPI_FILE.write_text(render_schema(create_app()), encoding="utf-8", newline="\n")
    print(f"Wrote {OPENAPI_FILE}")


def run_setup() -> None:
    settings = Settings()
    owner = create_engine(OwnerSettings().database_url, hide_parameters=True)
    set_up_database(owner, settings)
    print(f"Database {settings.db_name} is ready for {settings.db_app_user}.")


def run_seed() -> None:
    owner = create_engine(OwnerSettings().database_url, hide_parameters=True)
    with Session(owner) as db, db.begin():
        seed(db, DemoSettings(), SystemClock().now())
    print("Simulated data is loaded.")


def run_reset(every_night: bool) -> None:
    owner = create_engine(OwnerSettings().database_url, hide_parameters=True)
    demo = DemoSettings()
    if every_night:
        configure_logging()
        reset_every_night(owner, demo)
    with Session(owner) as db, db.begin():
        reset(db, demo, SystemClock().now())
    print("The demo is back to the simulated data.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="refundry.manage")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("openapi", help="rewrite backend/openapi.json").set_defaults(
        run=write_openapi
    )
    commands.add_parser("setup", help="create the app role and migrate").set_defaults(run=run_setup)
    commands.add_parser("seed", help="load simulated data").set_defaults(run=run_seed)
    resetting = commands.add_parser("reset", help="delete every case and load the simulated data")
    resetting.add_argument("--every-night", action="store_true", help="keep running, at 03:00 IST")
    arguments = parser.parse_args()
    if arguments.command == "reset":
        run_reset(arguments.every_night)
    else:
        arguments.run()


if __name__ == "__main__":
    main()
