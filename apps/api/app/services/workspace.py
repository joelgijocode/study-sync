"""Group tasks (deadlines), shared notes, and each student's deadline list. Members only."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import bad_request, forbidden, not_found
from app.models import Course, GroupMember, GroupNote, GroupTask, Profile, StudyGroup
from app.schemas.social import PersonBrief
from app.schemas.workspace import NoteCreate, NoteOut, NoteUpdate, TaskCreate, TaskOut, TaskUpdate

from .notifications import notify
from .sessions import _member_group

MAX_OPEN_TASKS = 100
MAX_NOTES = 200


def _now() -> datetime:
    return datetime.now(UTC)


def _brief(p: Profile | None) -> PersonBrief | None:
    return PersonBrief(id=p.id, display_name=p.display_name, major=p.major, year=p.year) if p else None


def _role(g: StudyGroup, pid: uuid.UUID) -> str | None:
    return next((m.role for m in g.members if m.profile_id == pid), None)


def task_out(db: Session, t: GroupTask, g: StudyGroup, me: Profile) -> TaskOut:
    course = db.get(Course, g.course_id)
    return TaskOut(
        id=t.id, group_id=g.id, group_name=g.name, course_code=course.code if course else g.course_id,
        title=t.title, due_at=t.due_at, assignee=_brief(db.get(Profile, t.assignee_id) if t.assignee_id else None),
        done=t.done_at is not None, done_at=t.done_at,
        overdue=t.done_at is None and t.due_at is not None and t.due_at < _now(),
        can_delete=t.created_by == me.id or _role(g, me.id) == "owner", created_at=t.created_at,
    )


def _check_assignee(g: StudyGroup, assignee: uuid.UUID | None) -> None:
    if assignee is not None and _role(g, assignee) is None:
        raise bad_request("not_a_member", "Tasks can only be assigned to group members")


def _check_due(due: datetime | None) -> None:
    if due is not None and due.tzinfo is None:
        raise bad_request("timezone_required", "Times must include a timezone")


def _notify_assignee(db: Session, me: Profile, g: StudyGroup, t: GroupTask) -> None:
    if t.assignee_id and t.assignee_id != me.id:
        due = f"Due {t.due_at.strftime('%b %-d')}" if t.due_at else None
        notify(db, [t.assignee_id], "task_assigned", f"{me.display_name} assigned you “{t.title}”",
               f"{g.name}{' · ' + due if due else ''}", f"/groups/{g.id}")


def list_tasks(db: Session, me: Profile, group_id: uuid.UUID) -> list[TaskOut]:
    g = _member_group(db, me, group_id)
    rows = db.scalars(select(GroupTask).where(GroupTask.group_id == g.id).order_by(
        GroupTask.done_at.is_not(None), GroupTask.due_at.asc().nulls_last(), GroupTask.created_at))
    return [task_out(db, t, g, me) for t in rows]


def create_task(db: Session, me: Profile, group_id: uuid.UUID, body: TaskCreate) -> TaskOut:
    g = _member_group(db, me, group_id)
    _check_assignee(g, body.assignee_id)
    _check_due(body.due_at)
    open_count = len(list(db.scalars(select(GroupTask.id).where(GroupTask.group_id == g.id,
                                                                GroupTask.done_at.is_(None)))))
    if open_count >= MAX_OPEN_TASKS:
        raise bad_request("too_many_tasks", "This group has too many open tasks. Finish some first.")
    t = GroupTask(group_id=g.id, title=body.title.strip(), due_at=body.due_at, assignee_id=body.assignee_id,
                  created_by=me.id)
    db.add(t)
    db.flush()
    _notify_assignee(db, me, g, t)
    db.commit()
    db.refresh(t)
    return task_out(db, t, g, me)


def _member_task(db: Session, me: Profile, task_id: uuid.UUID) -> tuple[GroupTask, StudyGroup]:
    t = db.get(GroupTask, task_id)
    if t is None:
        raise not_found("Task")
    return t, _member_group(db, me, t.group_id)


def update_task(db: Session, me: Profile, task_id: uuid.UUID, body: TaskUpdate) -> TaskOut:
    t, g = _member_task(db, me, task_id)
    data = body.model_dump(exclude_unset=True)
    if "assignee_id" in data:
        _check_assignee(g, data["assignee_id"])
    if "due_at" in data:
        _check_due(data["due_at"])
    reassigned = "assignee_id" in data and data["assignee_id"] != t.assignee_id
    if "title" in data and data["title"] is not None:
        t.title = data["title"].strip()
    if "due_at" in data:
        t.due_at = data["due_at"]
    if "assignee_id" in data:
        t.assignee_id = data["assignee_id"]
    if data.get("done") is True and t.done_at is None:
        t.done_at, t.done_by = _now(), me.id
    elif data.get("done") is False:
        t.done_at, t.done_by = None, None
    if reassigned:
        _notify_assignee(db, me, g, t)
    db.commit()
    db.refresh(t)
    return task_out(db, t, g, me)


def delete_task(db: Session, me: Profile, task_id: uuid.UUID) -> None:
    t, g = _member_task(db, me, task_id)
    if t.created_by != me.id and _role(g, me.id) != "owner":
        raise forbidden("Only the task's creator or the group owner can delete it")
    db.delete(t)
    db.commit()


def my_deadlines(db: Session, me: Profile, days: int = 30) -> list[TaskOut]:
    """Open tasks with a due date in my groups that are mine or unassigned: overdue and upcoming."""
    group_ids = select(GroupMember.group_id).where(GroupMember.profile_id == me.id)
    rows = db.scalars(select(GroupTask).where(
        GroupTask.group_id.in_(group_ids), GroupTask.done_at.is_(None), GroupTask.due_at.is_not(None),
        GroupTask.due_at < _now() + timedelta(days=days),
        or_(GroupTask.assignee_id == me.id, GroupTask.assignee_id.is_(None)),
    ).order_by(GroupTask.due_at).limit(50))
    return [task_out(db, t, db.get(StudyGroup, t.group_id), me) for t in rows]


def note_out(db: Session, n: GroupNote, me: Profile) -> NoteOut:
    return NoteOut(id=n.id, title=n.title, body=n.body, pinned=n.pinned,
                   author=_brief(db.get(Profile, n.author_id) if n.author_id else None),
                   is_author=n.author_id == me.id, created_at=n.created_at, updated_at=n.updated_at)


def list_notes(db: Session, me: Profile, group_id: uuid.UUID) -> list[NoteOut]:
    g = _member_group(db, me, group_id)
    rows = db.scalars(select(GroupNote).where(GroupNote.group_id == g.id)
                      .order_by(GroupNote.pinned.desc(), GroupNote.created_at.desc()))
    return [note_out(db, n, me) for n in rows]


def create_note(db: Session, me: Profile, group_id: uuid.UUID, body: NoteCreate) -> NoteOut:
    g = _member_group(db, me, group_id)
    if len(list(db.scalars(select(GroupNote.id).where(GroupNote.group_id == g.id)))) >= MAX_NOTES:
        raise bad_request("too_many_notes", "This group has reached the note limit")
    n = GroupNote(group_id=g.id, author_id=me.id, title=body.title.strip(), body=body.body.strip())
    db.add(n)
    db.commit()
    db.refresh(n)
    return note_out(db, n, me)


def update_note(db: Session, me: Profile, note_id: uuid.UUID, body: NoteUpdate) -> NoteOut:
    n = db.get(GroupNote, note_id)
    if n is None:
        raise not_found("Note")
    _member_group(db, me, n.group_id)
    data = body.model_dump(exclude_unset=True)
    if ("title" in data or "body" in data) and n.author_id != me.id:
        raise forbidden("Only the author can edit this note")
    for k in ("title", "body"):
        if data.get(k) is not None:
            setattr(n, k, data[k].strip())
    if data.get("pinned") is not None:  # any member can pin
        n.pinned = data["pinned"]
    db.commit()
    db.refresh(n)
    return note_out(db, n, me)


def delete_note(db: Session, me: Profile, note_id: uuid.UUID) -> None:
    n = db.get(GroupNote, note_id)
    if n is None:
        raise not_found("Note")
    g = _member_group(db, me, n.group_id)
    if n.author_id != me.id and _role(g, me.id) != "owner":
        raise forbidden("Only the author or the group owner can delete this note")
    db.delete(n)
    db.commit()
