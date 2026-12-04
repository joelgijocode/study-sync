from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import current_profile
from app.db.session import get_db
from app.models import Profile, StudyGroup
from app.schemas.activity import (
    FeedbackBatch,
    MarkRead,
    NotificationList,
    NotificationOut,
    RsvpIn,
    SessionCreate,
    SessionOut,
    SessionUpdate,
)
from app.services import notifications as notes
from app.services import sessions as svc

router = APIRouter(tags=["activity"])


@router.get("/notifications", response_model=NotificationList)
def list_notifications(unread_only: bool = False, me: Profile = Depends(current_profile),
                       db: Session = Depends(get_db)) -> NotificationList:
    items = [NotificationOut(id=n.id, kind=n.kind, title=n.title, body=n.body, link=n.link,
                             read=n.read_at is not None, created_at=n.created_at)
             for n in notes.list_for(db, me, unread_only)]
    return NotificationList(items=items, unread=notes.unread_count(db, me))


@router.post("/notifications/read", status_code=204)
def mark_notifications_read(body: MarkRead, me: Profile = Depends(current_profile),
                            db: Session = Depends(get_db)) -> None:
    notes.mark_read(db, me, body.ids)


def _out(db: Session, s, me: Profile) -> SessionOut:
    return svc.session_out(db, s, db.get(StudyGroup, s.group_id), me)


@router.get("/groups/{group_id}/sessions", response_model=list[SessionOut])
def group_sessions(group_id: uuid.UUID, me: Profile = Depends(current_profile),
                   db: Session = Depends(get_db)) -> list[SessionOut]:
    return svc.list_group_sessions(db, me, group_id)


@router.post("/groups/{group_id}/sessions", response_model=SessionOut, status_code=201)
def create_session(group_id: uuid.UUID, body: SessionCreate, me: Profile = Depends(current_profile),
                   db: Session = Depends(get_db)) -> SessionOut:
    return _out(db, svc.create_session(db, me, group_id, body), me)


@router.get("/sessions/upcoming", response_model=list[SessionOut])
def upcoming_sessions(days: int = Query(14, ge=1, le=60), me: Profile = Depends(current_profile),
                      db: Session = Depends(get_db)) -> list[SessionOut]:
    return svc.my_upcoming(db, me, days)


@router.patch("/sessions/{session_id}", response_model=SessionOut)
def update_session(session_id: uuid.UUID, body: SessionUpdate, me: Profile = Depends(current_profile),
                   db: Session = Depends(get_db)) -> SessionOut:
    return _out(db, svc.update_session(db, me, session_id, body), me)


@router.put("/sessions/{session_id}/rsvp", response_model=SessionOut)
def rsvp(session_id: uuid.UUID, body: RsvpIn, me: Profile = Depends(current_profile),
         db: Session = Depends(get_db)) -> SessionOut:
    return _out(db, svc.rsvp(db, me, session_id, body.status), me)


@router.post("/sessions/{session_id}/check-in", response_model=SessionOut)
def check_in(session_id: uuid.UUID, me: Profile = Depends(current_profile),
             db: Session = Depends(get_db)) -> SessionOut:
    return _out(db, svc.check_in(db, me, session_id), me)


@router.post("/sessions/{session_id}/feedback", status_code=201)
def feedback(session_id: uuid.UUID, body: FeedbackBatch, me: Profile = Depends(current_profile),
             db: Session = Depends(get_db)) -> dict[str, int]:
    return {"saved": svc.give_feedback(db, me, session_id, body.items)}
