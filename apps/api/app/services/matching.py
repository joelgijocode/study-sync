"""Bridge between the database and the pure matching engine."""

from __future__ import annotations

import uuid
from collections import defaultdict

from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from studysync_matching import (
    DEFAULT_CONFIG,
    Attendance,
    Catalog,
    Component,
    Goal,
    GroupPreference,
    MatchingConfig,
    MatchResult,
    Student,
    StudyEnvironment,
    TimeSlot,
    TopicRating,
    hard_filter,
    rank_matches,
    score_pair,
)
from studysync_matching import Course as EngineCourse

from app.core.errors import not_found
from app.models import Block, Connection, Course, Enrollment, MatchingConfigRow, Profile, Topic
from app.schemas.common import CourseBrief, Slot
from app.schemas.matching import ComponentOut, MatchOut, TopicHelp

from .profiles import public_profile, require_onboarded

LABELS = {
    Component.SCHEDULE: "Schedule overlap",
    Component.COMPLEMENTARITY: "Complementary strengths",
    Component.SHARED_COURSES: "Shared courses",
    Component.GOALS: "Learning goals",
    Component.RELIABILITY: "Reliability",
    Component.PREFERENCES: "Study preferences",
}
_GOALS = {"pass": Goal.PASS, "solid": Goal.SOLID, "mastery": Goal.MASTERY}


def active_config(db: Session) -> MatchingConfig:
    row = db.scalar(select(MatchingConfigRow).where(MatchingConfigRow.is_active.is_(True)))
    return MatchingConfig.model_validate(row.config) if row else DEFAULT_CONFIG


def load_catalog(db: Session, course_ids: set[str]) -> Catalog:
    if not course_ids:
        return Catalog()
    courses = db.scalars(select(Course).where(Course.id.in_(course_ids))).all()
    topics = defaultdict(dict)
    for t in db.scalars(select(Topic).where(Topic.course_id.in_(course_ids))):
        topics[t.course_id][t.slug] = t.name
    return Catalog(courses={c.id: EngineCourse(id=c.id, code=c.code, title=c.title, topics=topics[c.id])
                            for c in courses})


def _blocked_map(db: Session, ids: set[uuid.UUID]) -> dict[uuid.UUID, set[str]]:
    out: dict[uuid.UUID, set[str]] = defaultdict(set)
    if not ids:
        return out
    rows = db.scalars(select(Block).where(or_(Block.blocker_id.in_(ids), Block.blocked_id.in_(ids))))
    for b in rows:
        out[b.blocker_id].add(str(b.blocked_id))
    return out


def to_engine(p: Profile, topic_slugs: dict[str, tuple[str, str]], blocked: set[str],
              attendance: tuple[int, int] = (0, 0)) -> Student:
    """Convert a profile row to an engine Student. `topic_slugs` maps topic id -> (course_id, slug)."""
    enrolled = {e.course_id for e in p.enrollments}
    ratings = tuple(
        TopicRating(course_id=topic_slugs[t.topic_id][0], topic_id=topic_slugs[t.topic_id][1], level=t.level)
        for t in p.topics
        if t.topic_id in topic_slugs and topic_slugs[t.topic_id][0] in enrolled
    )
    return Student(
        id=str(p.id),
        university_id=p.university_id or "",
        display_name=p.display_name,
        courses={e.course_id: _GOALS[e.goal] for e in p.enrollments},
        availability=tuple(TimeSlot(weekday=s.weekday, start_min=s.start_min, end_min=s.end_min)
                           for s in p.availability),
        topics=ratings,
        environments=frozenset(StudyEnvironment(e) for e in (p.environments or [])),
        group_preference=GroupPreference(p.group_preference),
        preferred_group_size=p.preferred_group_size,
        discoverable=p.discoverable and p.onboarding_completed_at is not None,
        blocked=frozenset(blocked),
        attendance=Attendance(attended=attendance[0], scheduled=attendance[1]),
    )


def _topic_slug_map(db: Session, profiles: list[Profile]) -> dict[str, tuple[str, str]]:
    ids = {t.topic_id for p in profiles for t in p.topics}
    if not ids:
        return {}
    return {t.id: (t.course_id, t.slug) for t in db.scalars(select(Topic).where(Topic.id.in_(ids)))}


def to_engine_many(db: Session, profiles: list[Profile]) -> dict[uuid.UUID, Student]:
    slugs = _topic_slug_map(db, profiles)
    from .sessions import attendance_counts  # local import avoids a cycle

    ids = {p.id for p in profiles}
    blocked = _blocked_map(db, ids)
    att = attendance_counts(db, ids)
    return {p.id: to_engine(p, slugs, blocked.get(p.id, set()), att.get(p.id, (0, 0))) for p in profiles}


def classmates(db: Session, viewer: Profile, course_ids: set[str] | None = None) -> list[Profile]:
    """Onboarded, discoverable students at the viewer's university sharing at least one course."""
    courses = course_ids if course_ids is not None else {e.course_id for e in viewer.enrollments}
    if not courses:
        return []
    q = (
        select(Profile)
        .join(Enrollment, Enrollment.profile_id == Profile.id)
        .where(Enrollment.course_id.in_(courses), Profile.id != viewer.id,
               Profile.university_id == viewer.university_id,
               Profile.onboarding_completed_at.is_not(None), Profile.discoverable.is_(True))
        .distinct()
    )
    return list(db.scalars(q))


def _connections_with(db: Session, viewer_id: uuid.UUID, other_ids: set[uuid.UUID]) -> dict[uuid.UUID, Connection]:
    if not other_ids:
        return {}
    rows = db.scalars(select(Connection).where(
        Connection.status.in_(("pending", "accepted")),
        or_((Connection.requester_id == viewer_id) & Connection.addressee_id.in_(other_ids),
            (Connection.addressee_id == viewer_id) & Connection.requester_id.in_(other_ids)),
    ))
    return {(c.addressee_id if c.requester_id == viewer_id else c.requester_id): c for c in rows}


def to_match_out(db: Session, result: MatchResult, other: Profile, cfg: MatchingConfig, catalog: Catalog,
                 connection: Connection | None) -> MatchOut:
    weights = cfg.weights.model_dump()
    total_w = cfg.weights.total()
    return MatchOut(
        student=public_profile(db, other),
        score=round(result.score, 4),
        percent=result.percent,
        config_version=result.config_version,
        components=[
            ComponentOut(name=c.name.value, label=LABELS[c.name], score=round(c.score, 4),
                         weight=round(weights[c.name.value] / total_w, 4), explanation=c.explanation)
            for c in result.public_components()
        ],
        reasons=result.top_reasons(cfg),
        shared_courses=[CourseBrief(id=cid, code=catalog.course_code(cid),
                                    title=catalog.courses[cid].title if cid in catalog.courses else cid)
                        for cid in result.shared_courses],
        overlapping_slots=[Slot(weekday=s.weekday, start_min=s.start_min, end_min=s.end_min)
                           for s in result.overlapping_blocks],
        overlap_minutes=sum(s.minutes for s in result.overlapping_blocks),
        you_can_help=[TopicHelp(course_code=catalog.course_code(t.course_id), topic_name=t.name)
                      for t in result.you_can_help],
        they_can_help=[TopicHelp(course_code=catalog.course_code(t.course_id), topic_name=t.name)
                       for t in result.they_can_help],
        connection_status=connection.status if connection else None,
        connection_id=str(connection.id) if connection else None,
    )


def list_matches(db: Session, viewer: Profile, course_id: str | None = None, limit: int = 20) -> list[MatchOut]:
    require_onboarded(viewer)
    if course_id is not None and course_id not in {e.course_id for e in viewer.enrollments}:
        return []
    others = classmates(db, viewer, {course_id} if course_id else None)
    engine = to_engine_many(db, [viewer, *others])
    cfg = active_config(db)
    catalog = load_catalog(db, {e.course_id for e in viewer.enrollments})
    ranked = rank_matches(engine[viewer.id], [engine[o.id] for o in others], cfg, catalog,
                          course_id=course_id, limit=limit)
    by_id = {str(o.id): o for o in others}
    conns = _connections_with(db, viewer.id, {uuid.UUID(r.candidate_id) for r in ranked})
    return [to_match_out(db, r, by_id[r.candidate_id], cfg, catalog, conns.get(uuid.UUID(r.candidate_id)))
            for r in ranked]


def match_detail(db: Session, viewer: Profile, other_id: uuid.UUID) -> MatchOut:
    require_onboarded(viewer)
    other = db.get(Profile, other_id)
    if other is None or other.university_id != viewer.university_id:
        raise not_found("Student")
    engine = to_engine_many(db, [viewer, other])
    a, b = engine[viewer.id], engine[other.id]
    if hard_filter(a, b) is not None:
        raise not_found("Student")
    cfg = active_config(db)
    catalog = load_catalog(db, set(a.courses) | set(b.courses))
    result = score_pair(a, b, cfg, catalog)
    conn = _connections_with(db, viewer.id, {other.id}).get(other.id)
    return to_match_out(db, result, other, cfg, catalog, conn)
