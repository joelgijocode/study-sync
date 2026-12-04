"""In-app notifications. Writers add rows inside their own transaction; callers commit."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Notification, Profile

MAX_LISTED = 50


def notify(db: Session, recipients: Iterable[uuid.UUID], kind: str, title: str,
           body: str | None = None, link: str | None = None) -> None:
    for pid in dict.fromkeys(recipients):
        db.add(Notification(profile_id=pid, kind=kind, title=title[:160], body=(body or "")[:300] or None,
                            link=link))


def list_for(db: Session, me: Profile, unread_only: bool = False) -> list[Notification]:
    q = select(Notification).where(Notification.profile_id == me.id)
    if unread_only:
        q = q.where(Notification.read_at.is_(None))
    return list(db.scalars(q.order_by(Notification.created_at.desc()).limit(MAX_LISTED)))


def unread_count(db: Session, me: Profile) -> int:
    return db.scalar(select(func.count()).select_from(Notification).where(
        Notification.profile_id == me.id, Notification.read_at.is_(None))) or 0


def mark_read(db: Session, me: Profile, ids: list[uuid.UUID] | None) -> None:
    q = update(Notification).where(Notification.profile_id == me.id, Notification.read_at.is_(None))
    if ids:
        q = q.where(Notification.id.in_(ids))
    db.execute(q.values(read_at=datetime.now(UTC)))
    db.commit()
