"""The current time, and calendar dates in India."""

from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated, Protocol
from zoneinfo import ZoneInfo

from fastapi import Depends, Request

INDIA = ZoneInfo("Asia/Kolkata")


class Clock(Protocol):
    def now(self) -> datetime:
        """The current time in UTC."""
        ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


def _get_clock(request: Request) -> Clock:
    clock: Clock = request.app.state.clock
    return clock


CurrentClock = Annotated[Clock, Depends(_get_clock)]


def india_date(instant: datetime) -> date:
    if instant.tzinfo is None:
        raise ValueError("The time needs a time zone.")
    return instant.astimezone(INDIA).date()


def india_day_bounds(day: date) -> tuple[datetime, datetime]:
    """The UTC start of an India day, and the start of the next one."""
    start = datetime.combine(day, time(), INDIA)
    end = datetime.combine(day + timedelta(days=1), time(), INDIA)
    return start.astimezone(UTC), end.astimezone(UTC)
