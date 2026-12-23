from datetime import UTC, datetime, timedelta

import pytest

from refundry.seed import shift_for

NEWEST = datetime(2026, 12, 22, 8, 40, tzinfo=UTC)


@pytest.mark.parametrize(
    ("after_newest", "weeks"),
    [
        (timedelta(days=-30), 0),
        (timedelta(days=7, seconds=-1), 0),
        (timedelta(days=7), 1),
        (timedelta(days=100), 14),
    ],
)
def test_the_newest_case_is_never_a_week_old_or_in_the_future(
    after_newest: timedelta, weeks: int
) -> None:
    assert shift_for(NEWEST + after_newest) == timedelta(weeks=weeks)
