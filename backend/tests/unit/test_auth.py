import pytest

from refundry.core.errors import AppError, ErrorCode
from refundry.core.security import (
    check_csrf,
    csrf_token_for,
    hash_session_token,
    new_session_token,
)
from refundry.modules.auth.limiter import MAX_FAILURES, WINDOW, LoginLimiter
from tests.clock import FakeClock

ASHA = ("asha", "10.0.0.1")


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


def refused(limiter: LoginLimiter, key: tuple[str, str] = ASHA) -> int | None:
    """The seconds to wait, or None if the attempt was let through."""
    try:
        limiter.attempt(key)
    except AppError as error:
        assert error.code is ErrorCode.TOO_MANY_ATTEMPTS
        assert error.headers is not None
        return int(error.headers["Retry-After"])
    return None


def test_the_sixth_attempt_waits_for_the_first_to_age_out(clock: FakeClock) -> None:
    limiter = LoginLimiter(clock)
    for _ in range(MAX_FAILURES):
        assert refused(limiter) is None
        clock.advance(minutes=1)
    assert refused(limiter) == 10 * 60
    assert refused(limiter, ("asha", "10.0.0.2")) is None
    assert refused(limiter, ("meera", "10.0.0.1")) is None
    clock.advance(minutes=9, seconds=59)
    assert refused(limiter) == 1
    clock.advance(seconds=1)
    assert refused(limiter) is None


def test_success_clears_the_count(clock: FakeClock) -> None:
    limiter = LoginLimiter(clock)
    for _ in range(MAX_FAILURES):
        limiter.attempt(ASHA)
    limiter.succeeded(ASHA)
    assert refused(limiter) is None


def test_memory_is_bounded(clock: FakeClock) -> None:
    limiter = LoginLimiter(clock, max_keys=3)
    for name in "abcd":
        limiter.attempt((name, ""))
    assert list(limiter._attempts) == [("b", ""), ("c", ""), ("d", "")]
    clock.time += WINDOW
    limiter.attempt(ASHA)
    assert list(limiter._attempts) == [ASHA]


def test_csrf_token_belongs_to_one_session() -> None:
    first, second = new_session_token(), new_session_token()
    assert csrf_token_for(first) == csrf_token_for(first)
    assert csrf_token_for(first) not in {first, hash_session_token(first).hex()}
    check_csrf(csrf_token_for(first), csrf_token_for(first))
    for wrong in ("", csrf_token_for(second), "é"):
        with pytest.raises(AppError) as error:
            check_csrf(csrf_token_for(first), wrong)
        assert error.value.code is ErrorCode.CSRF_FAILED
