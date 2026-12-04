from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import current_profile
from app.db.session import get_db
from app.models import Profile
from app.schemas.social import GroupOut
from app.schemas.workspace import (
    AnalyticsOut,
    AutoGroupCreate,
    AutoGroupOut,
    NoteCreate,
    NoteOut,
    NoteUpdate,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from app.services import insights, social
from app.services import workspace as ws

router = APIRouter(tags=["workspace"])


@router.get("/groups/{group_id}/tasks", response_model=list[TaskOut])
def list_tasks(group_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return ws.list_tasks(db, me, group_id)


@router.post("/groups/{group_id}/tasks", response_model=TaskOut, status_code=201)
def create_task(group_id: uuid.UUID, body: TaskCreate, me: Profile = Depends(current_profile),
                db: Session = Depends(get_db)):
    return ws.create_task(db, me, group_id, body)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: uuid.UUID, body: TaskUpdate, me: Profile = Depends(current_profile),
                db: Session = Depends(get_db)):
    return ws.update_task(db, me, task_id, body)


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)) -> None:
    ws.delete_task(db, me, task_id)


@router.get("/me/deadlines", response_model=list[TaskOut])
def deadlines(days: int = Query(30, ge=1, le=120), me: Profile = Depends(current_profile),
              db: Session = Depends(get_db)):
    return ws.my_deadlines(db, me, days)


@router.get("/groups/{group_id}/notes", response_model=list[NoteOut])
def list_notes(group_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return ws.list_notes(db, me, group_id)


@router.post("/groups/{group_id}/notes", response_model=NoteOut, status_code=201)
def create_note(group_id: uuid.UUID, body: NoteCreate, me: Profile = Depends(current_profile),
                db: Session = Depends(get_db)):
    return ws.create_note(db, me, group_id, body)


@router.patch("/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: uuid.UUID, body: NoteUpdate, me: Profile = Depends(current_profile),
                db: Session = Depends(get_db)):
    return ws.update_note(db, me, note_id, body)


@router.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)) -> None:
    ws.delete_note(db, me, note_id)


@router.get("/me/analytics", response_model=AnalyticsOut)
def analytics(me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return insights.analytics(db, me)


@router.get("/courses/{course_id}/auto-group", response_model=AutoGroupOut,
            summary="Propose the best group for me among classmates without a group in this course")
def propose(course_id: str, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return insights.propose_group(db, me, course_id)


@router.post("/courses/{course_id}/auto-group", response_model=GroupOut, status_code=201,
             summary="Create the proposed group and invite its members")
def create_proposed(course_id: str, body: AutoGroupCreate, me: Profile = Depends(current_profile),
                    db: Session = Depends(get_db)):
    return social.group_out(db, insights.create_proposed_group(db, me, course_id, body), me)
