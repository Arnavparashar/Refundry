from datetime import UTC, date, datetime, timedelta

import pytest

from refundry.core.clock import INDIA, SystemClock, india_date, india_day_bounds


def test_half_past_midnight_belongs_to_the_india_day() -> None:
    paid_at = datetime(2026, 12, 21, 0, 30, tzinfo=INDIA)
    assert paid_at.astimezone(UTC) == datetime(2026, 12, 20, 19, 0, tzinfo=UTC)
    assert india_date(paid_at.astimezone(UTC)) == date(2026, 12, 21)
    start, end = india_day_bounds(date(2026, 12, 21))
    assert start <= paid_at < end


def test_day_bounds() -> None:
    start, end = india_day_bounds(date(2026, 12, 21))
    assert start == datetime(2026, 12, 20, 18, 30, tzinfo=UTC)
    assert end == datetime(2026, 12, 21, 18, 30, tzinfo=UTC)
    assert india_date(start - timedelta(microseconds=1)) == date(2026, 12, 20)
    assert india_date(end - timedelta(microseconds=1)) == date(2026, 12, 21)
    assert india_date(end) == date(2026, 12, 22)


def test_a_time_without_a_zone_is_refused() -> None:
    with pytest.raises(ValueError, match="time zone"):
        india_date(datetime(2026, 12, 21))
    assert SystemClock().now().tzinfo is UTC
