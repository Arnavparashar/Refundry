"""Limits failed logins. Kept in memory, so it is correct for one API process only."""

import math
from datetime import datetime, timedelta
from threading import Lock

from refundry.core.clock import Clock
from refundry.core.errors import AppError, ErrorCode

MAX_FAILURES = 5
WINDOW = timedelta(minutes=15)
MAX_KEYS = 10_000

type Key = tuple[str, str]


class LoginLimiter:
    def __init__(self, clock: Clock, max_keys: int = MAX_KEYS) -> None:
        self._clock = clock
        self._max_keys = max_keys
        self._lock = Lock()
        # Ordered by latest attempt, so the entries to drop are always at the front.
        self._attempts: dict[Key, list[datetime]] = {}

    def attempt(self, key: Key) -> None:
        """Count an attempt as failed until `succeeded` says otherwise.

        Counting before the password is checked stops parallel requests from passing the limit.
        """
        with self._lock:
            now = self._clock.now()
            self._drop_old(now)
            recent = [at for at in self._attempts.get(key, []) if now - at < WINDOW]
            if len(recent) >= MAX_FAILURES:
                wait = math.ceil((recent[0] + WINDOW - now).total_seconds())
                raise AppError(
                    ErrorCode.TOO_MANY_ATTEMPTS,
                    "Too many failed sign-ins. Wait a few minutes and try again.",
                    headers={"Retry-After": str(wait)},
                )
            self._attempts.pop(key, None)
            if len(self._attempts) >= self._max_keys:
                del self._attempts[next(iter(self._attempts))]
            self._attempts[key] = [*recent, now]

    def succeeded(self, key: Key) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def _drop_old(self, now: datetime) -> None:
        while self._attempts:
            oldest = next(iter(self._attempts))
            if now - self._attempts[oldest][-1] < WINDOW:
                return
            del self._attempts[oldest]
