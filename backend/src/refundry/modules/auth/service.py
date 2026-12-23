from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy.orm import Session

from refundry.core.errors import AppError, ErrorCode
from refundry.core.security import csrf_token_for, hash_session_token, new_session_token
from refundry.modules.auth import repository
from refundry.modules.auth.limiter import LoginLimiter
from refundry.modules.auth.models import User, UserSession
from refundry.modules.auth.schemas import LoginRequest, Role, SessionUser, UserRef

SESSION_LIFETIME = timedelta(hours=8)

_hasher = PasswordHasher()
# Checked when the username is unknown, so that the answer takes as long as for a known one.
_UNUSED_HASH = _hasher.hash(new_session_token())


@dataclass(frozen=True)
class CurrentSession:
    id: UUID
    user: SessionUser
    csrf_token: str = field(repr=False)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def _password_matches(user: User | None, password: str) -> bool:
    try:
        _hasher.verify(user.password_hash if user else _UNUSED_HASH, password)
    except VerifyMismatchError:
        return False
    return user is not None


def _session_user(user: User) -> SessionUser:
    return SessionUser(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=Role(user.role),
    )


def login(
    db: Session, limiter: LoginLimiter, now: datetime, body: LoginRequest, address: str
) -> tuple[str, CurrentSession]:
    """Return the new session token and what it stands for."""
    username = body.username.lower()
    limiter.attempt((username, address))
    user = repository.user_by_username(db, username)
    if not _password_matches(user, body.password) or user is None:
        raise AppError(ErrorCode.INVALID_CREDENTIALS, "The username or password is not correct.")
    limiter.succeeded((username, address))
    return _open_session(db, now, user)


def enter_demo(
    db: Session, now: datetime, role: Role, old_token: str | None
) -> tuple[str, CurrentSession]:
    """Open a session with no password. The caller checks that the demo is on."""
    user = repository.first_user_with_role(db, role.value)
    if user is None:
        raise AppError(ErrorCode.NOT_FOUND, "The demo has no user with this role.")
    if old_token:
        repository.delete_session_with_token(db, hash_session_token(old_token))
    return _open_session(db, now, user)


def _open_session(db: Session, now: datetime, user: User) -> tuple[str, CurrentSession]:
    repository.delete_expired_sessions(db, now)
    token = new_session_token()
    session = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(token),
        created_at=now,
        expires_at=now + SESSION_LIFETIME,
    )
    db.add(session)
    db.flush()
    return token, CurrentSession(session.id, _session_user(user), csrf_token_for(token))


def find_session(db: Session, now: datetime, token: str | None) -> CurrentSession:
    found = repository.live_session(db, hash_session_token(token), now) if token else None
    if token is None or found is None:
        raise AppError(ErrorCode.NOT_AUTHENTICATED, "Your session has ended. Try again.")
    session, user = found
    return CurrentSession(session.id, _session_user(user), csrf_token_for(token))


def logout(db: Session, session: CurrentSession) -> None:
    repository.delete_session(db, session.id)


def user_refs(db: Session, ids: Collection[UUID]) -> Mapping[UUID, UserRef]:
    if not ids:
        return {}
    return {
        user.id: UserRef(id=user.id, display_name=user.display_name)
        for user in repository.users_by_id(db, ids)
    }
