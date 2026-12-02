from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session
from studysync_matching import TimeSlot
from studysync_matching.schedule import normalize

from app.core.config import get_settings
from app.core.errors import AppError, bad_request, not_found
from app.core.security import AuthUser
from app.models import AvailabilitySlot, Course, Enrollment, Profile, ProfileTopic, Topic, University
from app.schemas.common import CourseBrief, Slot
from app.schemas.profile import (
    EnrollmentIn,
    EnrollmentOut,
    MeOut,
    OnboardingState,
    ProfileUpdate,
    PublicProfile,
    TopicRatingIn,
    TopicRatingOut,
)

MAX_COURSES = 8
MAX_SLOTS = 40


def get_or_create_profile(db: Session, user: AuthUser) -> Profile:
    profile = db.get(Profile, user.id)
    if profile is None:
        profile = Profile(id=user.id, email=user.email, display_name="", environments=[])
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def _courses_by_id(db: Session, ids: set[str]) -> dict[str, Course]:
    if not ids:
        return {}
    return {c.id: c for c in db.scalars(select(Course).where(Course.id.in_(ids)))}


def _topics_by_id(db: Session, ids: set[str]) -> dict[str, Topic]:
    if not ids:
        return {}
    return {t.id: t for t in db.scalars(select(Topic).where(Topic.id.in_(ids)))}


def onboarding_state(p: Profile) -> OnboardingState:
    basics = bool(p.university_id and p.display_name and p.year)
    courses = bool(p.enrollments)
    availability = bool(p.availability)
    prefs = bool(p.environments)
    learning = bool(p.topics)
    return OnboardingState(
        has_basics=basics, has_courses=courses, has_availability=availability, has_preferences=prefs,
        has_learning_profile=learning, completed=p.onboarding_completed_at is not None,
    )


def me_out(db: Session, p: Profile) -> MeOut:
    courses = _courses_by_id(db, {e.course_id for e in p.enrollments})
    topics = _topics_by_id(db, {t.topic_id for t in p.topics})
    ratings = []
    for r in p.topics:
        t = topics.get(r.topic_id)
        if t is None:
            continue
        ratings.append(TopicRatingOut(topic_id=t.id, topic_name=t.name, course_id=t.course_id,
                                      course_code=courses[t.course_id].code if t.course_id in courses
                                      else t.course_id, level=r.level, source=r.source))
    ratings.sort(key=lambda r: (r.course_code, r.topic_name))
    enrollments = sorted(
        (EnrollmentOut(course=CourseBrief.model_validate(courses[e.course_id]), goal=e.goal)
         for e in p.enrollments if e.course_id in courses),
        key=lambda e: e.course.code,
    )
    return MeOut(
        id=p.id, email=p.email, university_id=p.university_id, display_name=p.display_name,
        major=p.major, year=p.year, bio=p.bio, group_preference=p.group_preference,
        preferred_group_size=p.preferred_group_size, environments=list(p.environments or []),
        discoverable=p.discoverable, onboarding_completed_at=p.onboarding_completed_at,
        courses=enrollments,
        availability=[Slot(weekday=s.weekday, start_min=s.start_min, end_min=s.end_min) for s in p.availability],
        topics=ratings, onboarding=onboarding_state(p),
    )


def update_profile(db: Session, p: Profile, body: ProfileUpdate) -> Profile:
    data = body.model_dump(exclude_unset=True)
    if "university_id" in data and data["university_id"] != p.university_id:
        if data["university_id"] is None or db.get(University, data["university_id"]) is None:
            raise bad_request("unknown_university", "That university isn't supported yet")
        p.enrollments.clear()
        p.topics.clear()
    for key, value in data.items():
        if value is None and key in ("display_name", "group_preference", "preferred_group_size",
                                     "environments", "discoverable"):
            continue
        setattr(p, key, value)
    db.commit()
    db.refresh(p)
    return p


def set_courses(db: Session, p: Profile, items: list[EnrollmentIn]) -> Profile:
    if not p.university_id:
        raise bad_request("university_required", "Choose your university first")
    if len(items) > MAX_COURSES:
        raise bad_request("too_many_courses", f"Pick at most {MAX_COURSES} courses")
    ids = [i.course_id for i in items]
    if len(set(ids)) != len(ids):
        raise bad_request("duplicate_course", "Each course can be added once")
    courses = _courses_by_id(db, set(ids))
    bad = [cid for cid in ids if cid not in courses or courses[cid].university_id != p.university_id]
    if bad:
        raise bad_request("unknown_course", "Some courses aren't in your university's catalog", bad)
    term = get_settings().current_term
    p.enrollments.clear()
    db.flush()
    for i in items:
        p.enrollments.append(Enrollment(profile_id=p.id, course_id=i.course_id, goal=i.goal, term=term))
    keep = set(ids)
    topics = _topics_by_id(db, {t.topic_id for t in p.topics})
    p.topics[:] = [t for t in p.topics if t.topic_id in topics and topics[t.topic_id].course_id in keep]
    db.commit()
    db.refresh(p)
    return p


def set_availability(db: Session, p: Profile, slots: list[Slot]) -> Profile:
    merged = normalize(TimeSlot(weekday=s.weekday, start_min=s.start_min, end_min=s.end_min) for s in slots)
    if len(merged) > MAX_SLOTS:
        raise bad_request("too_many_slots", f"Use at most {MAX_SLOTS} time blocks")
    p.availability.clear()
    db.flush()
    for s in merged:
        p.availability.append(AvailabilitySlot(profile_id=p.id, weekday=s.weekday,
                                               start_min=s.start_min, end_min=s.end_min))
    db.commit()
    db.refresh(p)
    return p


def validate_ratings(db: Session, p: Profile, ratings: list[TopicRatingIn]) -> dict[str, Topic]:
    ids = [r.topic_id for r in ratings]
    if len(set(ids)) != len(ids):
        raise bad_request("duplicate_topic", "Each topic can be rated once")
    topics = _topics_by_id(db, set(ids))
    enrolled = {e.course_id for e in p.enrollments}
    bad = [tid for tid in ids if tid not in topics or topics[tid].course_id not in enrolled]
    if bad:
        raise bad_request("unknown_topic", "Some topics aren't in your courses", bad)
    return topics


def set_topics(db: Session, p: Profile, ratings: list[TopicRatingIn], source: str = "self",
               ai_levels: dict[str, int] | None = None) -> Profile:
    validate_ratings(db, p, ratings)
    p.topics.clear()
    db.flush()
    for r in ratings:
        src = "ai_confirmed" if ai_levels and ai_levels.get(r.topic_id) == r.level else source
        p.topics.append(ProfileTopic(profile_id=p.id, topic_id=r.topic_id, level=r.level, source=src))
    db.commit()
    db.refresh(p)
    return p


def complete_onboarding(db: Session, p: Profile) -> Profile:
    s = onboarding_state(p)
    missing = [name for name, ok in (("basics", s.has_basics), ("courses", s.has_courses),
                                     ("availability", s.has_availability),
                                     ("learning_profile", s.has_learning_profile)) if not ok]
    if missing:
        raise AppError(409, "onboarding_incomplete", "Finish the remaining onboarding steps", missing)
    if p.onboarding_completed_at is None:
        p.onboarding_completed_at = datetime.now(UTC)
        db.commit()
    return p


def require_onboarded(p: Profile) -> None:
    if p.onboarding_completed_at is None:
        raise AppError(409, "onboarding_incomplete", "Finish onboarding to use this feature")


def public_profile(db: Session, other: Profile) -> PublicProfile:
    courses = _courses_by_id(db, {e.course_id for e in other.enrollments})
    topics = _topics_by_id(db, {t.topic_id for t in other.topics})
    strengths = sorted(topics[t.topic_id].name for t in other.topics if t.level >= 4 and t.topic_id in topics)
    return PublicProfile(
        id=other.id, display_name=other.display_name, major=other.major, year=other.year, bio=other.bio,
        group_preference=other.group_preference, preferred_group_size=other.preferred_group_size,
        environments=list(other.environments or []),
        courses=sorted((CourseBrief.model_validate(c) for c in courses.values()), key=lambda c: c.code),
        strengths=strengths,
    )


def get_visible_profile(db: Session, viewer: Profile, other_id: uuid.UUID) -> Profile:
    """Another student's profile, visible only within the same university and if discoverable."""
    other = db.get(Profile, other_id)
    if (other is None or other.id == viewer.id or other.university_id != viewer.university_id
            or other.onboarding_completed_at is None or not other.discoverable):
        raise not_found("Student")
    return other
