from datetime import UTC, datetime

import pytest

from refundry.reset import next_reset


@pytest.mark.parametrize(
    ("now", "due"),
    [
        # 02:59, 03:00 and 23:00 in India.
        ("2026-12-22T21:29", "2026-12-22T21:30"),
        ("2026-12-22T21:30", "2026-12-23T21:30"),
        ("2026-12-23T17:30", "2026-12-23T21:30"),
    ],
)
def test_next_reset_is_three_in_the_morning_in_india(now: str, due: str) -> None:
    at = datetime.fromisoformat(now).replace(tzinfo=UTC)
    assert next_reset(at) == datetime.fromisoformat(due).replace(tzinfo=UTC)
