from collections.abc import Collection, Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from refundry.modules.auth.models import User, UserSession


def user_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def first_user_with_role(db: Session, role: str) -> User | None:
    return db.scalar(select(User).where(User.role == role).order_by(User.username).limit(1))


def users_by_id(db: Session, ids: Collection[UUID]) -> Sequence[User]:
    return db.scalars(select(User).where(User.id.in_(ids))).all()


def live_session(db: Session, token_hash: bytes, now: datetime) -> tuple[UserSession, User] | None:
    row = db.execute(
        select(UserSession, User)
        .join(User, User.id == UserSession.user_id)
        .where(UserSession.token_hash == token_hash, UserSession.expires_at > now)
    ).one_or_none()
    return None if row is None else (row[0], row[1])


def delete_session(db: Session, session_id: UUID) -> None:
    db.execute(delete(UserSession).where(UserSession.id == session_id))


def delete_session_with_token(db: Session, token_hash: bytes) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == token_hash))


def delete_expired_sessions(db: Session, now: datetime) -> None:
    db.execute(delete(UserSession).where(UserSession.expires_at <= now))
