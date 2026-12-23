"""Puts the public demo back to the simulated data. Runs as the owner, never inside the API."""

import logging
import time
from datetime import datetime, timedelta

from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from refundry.core.clock import INDIA, SystemClock
from refundry.core.config import DemoSettings
from refundry.seed import seed

RESET_HOUR = 3
RETRY_SECONDS = 60

logger = logging.getLogger("refundry.reset")


def reset(db: Session, demo: DemoSettings, now: datetime) -> None:
    """Remove every case and payment, then load them again. Runs in the caller's transaction.

    Visitors see the old data until it commits. Users and sessions stay, so nobody is thrown out.
    """
    _check_is_demo(demo)
    # Waiting for ever behind a stuck request would make every later request wait too.
    db.execute(text("SET LOCAL lock_timeout = '10s'"))
    db.execute(text("TRUNCATE case_events, cases, payment_events, payments RESTART IDENTITY"))
    db.execute(text("ALTER SEQUENCE case_reference_seq RESTART"))
    seed(db, demo, now)


def _check_is_demo(demo: DemoSettings) -> None:
    if not demo.demo_access:
        raise SystemExit("Reset deletes every case. It only runs when DEMO_ACCESS is on.")


def next_reset(now: datetime) -> datetime:
    """The next 03:00 in India."""
    local = now.astimezone(INDIA)
    due = local.replace(hour=RESET_HOUR, minute=0, second=0, microsecond=0)
    return due if due > local else due + timedelta(days=1)


def reset_every_night(owner: Engine, demo: DemoSettings) -> None:
    _check_is_demo(demo)
    clock = SystemClock()
    while True:
        due = next_reset(clock.now())
        logger.info("Next reset at %s", due.isoformat())
        # Short sleeps, so a computer that was asleep still notices the time has passed.
        while (left := (due - clock.now()).total_seconds()) > 0:
            time.sleep(min(left, 60))
        while not _try_reset(owner, demo):
            time.sleep(RETRY_SECONDS)


def _try_reset(owner: Engine, demo: DemoSettings) -> bool:
    try:
        with Session(owner) as db, db.begin():
            reset(db, demo, SystemClock().now())
    except OperationalError:
        logger.exception("The reset failed. Trying again in %s seconds.", RETRY_SECONDS)
        return False
    logger.info("The demo is back to the simulated data.")
    return True
