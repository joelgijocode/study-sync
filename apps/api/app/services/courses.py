"""Student-added courses and topics.

The curated catalog can't cover every class, so students can add a course by code and
title. Added courses are shared with everyone at the university, marked unverified, and
deduplicated by normalized code. Students enrolled in an unverified course can add topics
to it; curated catalog topics stay fixed.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, bad_request, conflict, forbidden, not_found
from app.data.uw_catalog import course_id as make_course_id
from app.data.uw_catalog import slugify
from app.models import Course, Profile, Topic

MAX_COURSES_PER_DAY = 5
MAX_TOPICS_PER_COURSE = 12
_CODE = re.compile(r"^([A-Z][A-Z &]{0,9}[A-Z])\s*(\d{3}[A-Z]?)$")


def normalize_code(raw: str) -> str:
    """'math394' / ' Math  394 ' -> 'MATH 394'; 'info 200a' -> 'INFO 200A'. Raises on anything else."""
    text = re.sub(r"\s+", " ", raw.strip().upper())
    m = _CODE.match(text)
    if not m:
        raise bad_request("invalid_course_code", "Use a course code like MATH 394 or INFO 200")
    dept = re.sub(r"\s+", " ", m.group(1)).strip()
    return f"{dept} {m.group(2)}"


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _add_topics(db: Session, course: Course, names: list[str]) -> int:
    existing = {t.slug for t in course.topics}
    position = max((t.position for t in course.topics), default=-1) + 1
    added = 0
    for raw in names:
        name = _clean(raw)
        slug = slugify(name)
        if not slug or slug in existing:
            continue
        if len(existing) >= MAX_TOPICS_PER_COURSE:
            raise bad_request("too_many_topics", f"A course can have at most {MAX_TOPICS_PER_COURSE} topics")
        course.topics.append(Topic(id=f"{course.id}:{slug}", course_id=course.id, slug=slug, name=name,
                                   position=position))
        existing.add(slug)
        position += 1
        added += 1
    return added


def create_course(db: Session, me: Profile, code: str, title: str, topics: list[str]) -> Course:
    if not me.university_id:
        raise bad_request("university_required", "Choose your university first")
    normalized = normalize_code(code)
    existing = db.scalar(select(Course).where(Course.university_id == me.university_id,
                                              func.upper(Course.code) == normalized))
    if existing is not None:
        raise AppError(409, "course_exists", f"{existing.code} is already in the catalog",
                       {"course_id": existing.id})

    since = datetime.now(UTC) - timedelta(days=1)
    recent = db.scalar(select(func.count()).select_from(Course).where(
        Course.created_by == me.id, Course.created_at >= since))
    if recent >= MAX_COURSES_PER_DAY:
        raise AppError(429, "rate_limited", "You've added several courses today. Try again tomorrow.")

    cid = make_course_id(normalized) if me.university_id == "uw" else f"{me.university_id}-{slugify(normalized)}"
    if db.get(Course, cid) is not None:  # same slug, different spelling
        raise AppError(409, "course_exists", "That course is already in the catalog", {"course_id": cid})
    course = Course(id=cid, university_id=me.university_id, code=normalized, title=_clean(title),
                    department=normalized.rsplit(" ", 1)[0], is_verified=False, created_by=me.id)
    db.add(course)
    db.flush()
    _add_topics(db, course, topics)
    db.commit()
    db.refresh(course)
    return course


def add_topic(db: Session, me: Profile, course_id: str, name: str) -> Course:
    course = db.get(Course, course_id)
    if course is None or course.university_id != me.university_id:
        raise not_found("Course")
    if course.is_verified:
        raise forbidden("Topics for catalog courses are curated")
    if course_id not in {e.course_id for e in me.enrollments}:
        raise forbidden("Add the course to your profile before adding topics")
    if not _add_topics(db, course, [name]):
        raise conflict("topic_exists", "That topic is already listed")
    db.commit()
    db.refresh(course)
    return course
