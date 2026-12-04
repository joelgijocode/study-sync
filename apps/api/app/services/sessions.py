"""Study sessions: scheduling, RSVP, self check-in, and private post-session feedback.

Attendance is the only input to the matching engine's reliability component:
  scheduled = ended, non-cancelled sessions the student said they'd attend (or checked in to)
  attended  = those they checked in to
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from studysync_matching import score_pair

from app.core.errors import bad_request, conflict, forbidden, not_found
from app.models import Course, GroupMember, MatchFeedback, Profile, SessionAttendance, StudyGroup, StudySession
from app.schemas.activity import (
    AttendeeOut,
    FeedbackIn,
    SessionCreate,
    SessionOut,
    SessionUpdate,
)
from app.schemas.social import PersonBrief

from .notifications import notify

CHECK_IN_OPENS = timedelta(minutes=15)
CHECK_IN_CLOSES = timedelta(hours=3)
MAX_DURATION = timedelta(hours=6)
MIN_DURATION = timedelta(minutes=15)


def _now() -> datetime:
    return datetime.now(UTC)


def _member_group(db: Session, me: Profile, group_id: uuid.UUID) -> StudyGroup:
    g = db.get(StudyGroup, group_id)
    if g is None or not any(m.profile_id == me.id for m in g.members):
        raise not_found("Group")
    return g


def _member_session(db: Session, me: Profile, session_id: uuid.UUID) -> tuple[StudySession, StudyGroup]:
    s = db.get(StudySession, session_id)
    if s is None:
        raise not_found("Session")
    return s, _member_group(db, me, s.group_id)


def _validate_times(starts: datetime, ends: datetime, *, allow_past: bool = False) -> None:
    if starts.tzinfo is None or ends.tzinfo is None:
        raise bad_request("timezone_required", "Times must include a timezone")
    if ends - starts < MIN_DURATION or ends - starts > MAX_DURATION:
        raise bad_request("bad_duration", "Sessions must be between 15 minutes and 6 hours")
    if not allow_past and starts < _now() - timedelta(minutes=5):
        raise bad_request("in_the_past", "Pick a time in the future")
    if starts > _now() + timedelta(days=365):
        raise bad_request("too_far", "Schedule sessions within the next year")


def _course_code(db: Session, course_id: str) -> str:
    c = db.get(Course, course_id)
    return c.code if c else course_id


def session_out(db: Session, s: StudySession, g: StudyGroup, me: Profile) -> SessionOut:
    now = _now()
    by_profile = {a.profile_id: a for a in s.attendance}
    members = [db.get(Profile, m.profile_id) for m in g.members]
    mine = by_profile.get(me.id)
    ended = s.ends_at <= now
    can_check_in = (s.cancelled_at is None and s.starts_at - CHECK_IN_OPENS <= now <= s.ends_at + CHECK_IN_CLOSES
                    and not (mine and mine.checked_in_at))
    # Feedback: after it ends, for attendees who checked in, about others who checked in and aren't rated yet.
    to_rate: list[PersonBrief] = []
    if ended and s.cancelled_at is None and mine and mine.checked_in_at:
        rated = set(db.scalars(select(MatchFeedback.ratee_id).where(
            MatchFeedback.session_id == s.id, MatchFeedback.rater_id == me.id)))
        for p in members:
            a = by_profile.get(p.id) if p else None
            if p and p.id != me.id and a and a.checked_in_at and p.id not in rated:
                to_rate.append(PersonBrief(id=p.id, display_name=p.display_name, major=p.major, year=p.year))
    attendees = []
    for p in members:
        if p is None:
            continue
        a = by_profile.get(p.id)
        attendees.append(AttendeeOut(
            profile=PersonBrief(id=p.id, display_name=p.display_name, major=p.major, year=p.year),
            rsvp=a.rsvp if a else None,
            # Others only see that someone checked in, never anyone's history.
            checked_in=bool(a and a.checked_in_at),
        ))
    return SessionOut(
        id=s.id, group_id=g.id, group_name=g.name, course_code=_course_code(db, g.course_id),
        title=s.title, starts_at=s.starts_at, ends_at=s.ends_at, mode=s.mode, location=s.location, agenda=s.agenda,
        cancelled=s.cancelled_at is not None, is_creator=s.created_by == me.id,
        my_rsvp=mine.rsvp if mine else None, my_checked_in=bool(mine and mine.checked_in_at),
        can_check_in=can_check_in, status=("cancelled" if s.cancelled_at else "ended" if ended
                                           else "live" if s.starts_at <= now else "upcoming"),
        going_count=sum(1 for a in s.attendance if a.rsvp == "going"),
        attendees=attendees, to_rate=to_rate,
    )


def create_session(db: Session, me: Profile, group_id: uuid.UUID, body: SessionCreate) -> StudySession:
    g = _member_group(db, me, group_id)
    _validate_times(body.starts_at, body.ends_at)
    s = StudySession(group_id=g.id, title=body.title.strip(), starts_at=body.starts_at, ends_at=body.ends_at,
                     mode=body.mode, location=(body.location or "").strip() or None,
                     agenda=(body.agenda or "").strip() or None, created_by=me.id)
    s.attendance.append(SessionAttendance(profile_id=me.id, rsvp="going"))
    db.add(s)
    db.flush()
    when = body.starts_at.astimezone().strftime("%a %b %-d")
    notify(db, [m.profile_id for m in g.members if m.profile_id != me.id], "session_scheduled",
           f"{me.display_name} scheduled “{s.title}”", f"{g.name} · {when}", f"/groups/{g.id}")
    db.commit()
    db.refresh(s)
    return s


def update_session(db: Session, me: Profile, session_id: uuid.UUID, body: SessionUpdate) -> StudySession:
    s, g = _member_session(db, me, session_id)
    if s.created_by != me.id:
        raise forbidden("Only the person who scheduled this session can change it")
    if s.cancelled_at is not None:
        raise conflict("cancelled", "This session was cancelled")
    if body.cancel:
        s.cancelled_at = _now()
        notify(db, [m.profile_id for m in g.members if m.profile_id != me.id], "session_cancelled",
               f"“{s.title}” was cancelled", g.name, f"/groups/{g.id}")
    else:
        data = body.model_dump(exclude_unset=True, exclude={"cancel"})
        starts, ends = data.get("starts_at", s.starts_at), data.get("ends_at", s.ends_at)
        if "starts_at" in data or "ends_at" in data:
            _validate_times(starts, ends)
        for k, v in data.items():
            setattr(s, k, v.strip() if isinstance(v, str) else v)
    db.commit()
    db.refresh(s)
    return s


def list_group_sessions(db: Session, me: Profile, group_id: uuid.UUID) -> list[SessionOut]:
    g = _member_group(db, me, group_id)
    rows = db.scalars(select(StudySession).where(StudySession.group_id == g.id)
                      .order_by(StudySession.starts_at.desc()).limit(50))
    return [session_out(db, s, g, me) for s in rows]


def my_upcoming(db: Session, me: Profile, days: int = 14) -> list[SessionOut]:
    group_ids = select(GroupMember.group_id).where(GroupMember.profile_id == me.id)
    now = _now()
    rows = db.scalars(select(StudySession).where(
        StudySession.group_id.in_(group_ids), StudySession.cancelled_at.is_(None),
        StudySession.ends_at > now, StudySession.starts_at < now + timedelta(days=days),
    ).order_by(StudySession.starts_at))
    return [session_out(db, s, db.get(StudyGroup, s.group_id), me) for s in rows]


def rsvp(db: Session, me: Profile, session_id: uuid.UUID, status: str) -> StudySession:
    s, _ = _member_session(db, me, session_id)
    if s.cancelled_at is not None or s.ends_at <= _now():
        raise conflict("closed", "RSVPs are closed for this session")
    a = next((x for x in s.attendance if x.profile_id == me.id), None)
    if a is None:
        s.attendance.append(SessionAttendance(profile_id=me.id, rsvp=status))
    else:
        a.rsvp = status
    db.commit()
    db.refresh(s)
    return s


def check_in(db: Session, me: Profile, session_id: uuid.UUID) -> StudySession:
    s, _ = _member_session(db, me, session_id)
    now = _now()
    if s.cancelled_at is not None:
        raise conflict("cancelled", "This session was cancelled")
    if not (s.starts_at - CHECK_IN_OPENS <= now <= s.ends_at + CHECK_IN_CLOSES):
        raise conflict("check_in_closed", "Check-in opens 15 minutes before the session and closes 3 hours after")
    a = next((x for x in s.attendance if x.profile_id == me.id), None)
    if a is None:
        a = SessionAttendance(profile_id=me.id, rsvp="going")
        s.attendance.append(a)
    if a.checked_in_at is None:
        a.checked_in_at = now
    db.commit()
    db.refresh(s)
    return s


def give_feedback(db: Session, me: Profile, session_id: uuid.UUID, items: list[FeedbackIn]) -> int:
    from .matching import active_config, to_engine_many  # local import avoids a cycle

    s, _ = _member_session(db, me, session_id)
    if s.cancelled_at is not None or s.ends_at > _now():
        raise conflict("not_ended", "You can rate groupmates after the session ends")
    checked = {a.profile_id for a in s.attendance if a.checked_in_at}
    if me.id not in checked:
        raise forbidden("Only students who checked in can give feedback")
    ratee_ids = {i.profile_id for i in items}
    if not ratee_ids <= checked - {me.id}:
        raise bad_request("invalid_ratee", "You can only rate groupmates who attended this session")
    cfg = active_config(db)
    profiles = [me, *[db.get(Profile, pid) for pid in ratee_ids]]
    engine = to_engine_many(db, [p for p in profiles if p])
    saved = 0
    for item in items:
        exists = db.scalar(select(MatchFeedback).where(MatchFeedback.session_id == s.id,
                                                       MatchFeedback.rater_id == me.id,
                                                       MatchFeedback.ratee_id == item.profile_id))
        if exists:
            continue
        score = score_pair(engine[me.id], engine[item.profile_id], cfg).score
        db.add(MatchFeedback(session_id=s.id, rater_id=me.id, ratee_id=item.profile_id, helpful=item.helpful,
                             score_at_time=round(score, 4), config_version=cfg.version))
        saved += 1
    db.commit()
    return saved


def attendance_counts(db: Session, profile_ids: set[uuid.UUID]) -> dict[uuid.UUID, tuple[int, int]]:
    """(attended, scheduled) per profile, over ended, non-cancelled sessions."""
    if not profile_ids:
        return {}
    rows = db.execute(
        select(SessionAttendance.profile_id, SessionAttendance.rsvp, SessionAttendance.checked_in_at)
        .join(StudySession, StudySession.id == SessionAttendance.session_id)
        .where(SessionAttendance.profile_id.in_(profile_ids), StudySession.cancelled_at.is_(None),
               StudySession.ends_at <= _now(),
               or_(SessionAttendance.rsvp == "going", SessionAttendance.checked_in_at.is_not(None)))
    )
    out: dict[uuid.UUID, list[int]] = defaultdict(lambda: [0, 0])
    for pid, _rsvp, checked in rows:
        out[pid][1] += 1
        if checked is not None:
            out[pid][0] += 1
    return {k: (v[0], v[1]) for k, v in out.items()}

