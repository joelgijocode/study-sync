"""Draft creation, validation and confirmation for AI learning profiles."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime, timedelta
from functools import lru_cache

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError, bad_request, conflict, not_found
from app.models import Course, LearningProfileDraft, Profile, Topic
from app.schemas.ai import DraftCreate, DraftItem, DraftOut, RejectedItem
from app.schemas.profile import TopicRatingIn
from app.services.profiles import set_topics

from .base import PROMPT_VERSION, CourseTopics, ExtractionError, ExtractionRequest, LearningProfileExtractor
from .heuristic import HeuristicExtractor

_override: LearningProfileExtractor | None = None


def set_extractor_override(extractor: LearningProfileExtractor | None) -> None:
    """Test hook: force a specific extractor."""
    global _override
    _override = extractor


@lru_cache
def _configured(api_key: str | None, model: str | None, timeout: float) -> LearningProfileExtractor:
    if api_key and model:
        from .openai_provider import OpenAIExtractor

        return OpenAIExtractor(api_key, model, timeout)
    return HeuristicExtractor()


def get_extractor(settings: Settings | None = None) -> LearningProfileExtractor:
    if _override is not None:
        return _override
    s = settings or get_settings()
    return _configured(s.openai_api_key, s.openai_model, s.ai_timeout_seconds)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("’", "'").replace("“", '"').replace("”", '"')).strip().lower()


def validate_extraction(result, courses: list[Course], topics: list[Topic], text: str
                        ) -> tuple[list[DraftItem], list[RejectedItem]]:
    """Keep only items whose topic exists in the student's courses and whose evidence is in their text."""
    by_code = {c.code.lower(): c for c in courses}
    by_name: dict[tuple[str, str], Topic] = {}
    for t in topics:
        by_name[(t.course_id, t.name.lower())] = t
        by_name[(t.course_id, t.slug)] = t
    source = _norm(text)
    items: list[DraftItem] = []
    rejected: list[RejectedItem] = []
    seen: set[str] = set()
    for raw in result.topics:
        label = f"{raw.course_code} · {raw.topic}"
        course = by_code.get(raw.course_code.strip().lower())
        if course is None:
            rejected.append(RejectedItem(topic=label, reason="Course isn't one of yours"))
            continue
        topic = by_name.get((course.id, raw.topic.strip().lower()))
        if topic is None:
            rejected.append(RejectedItem(topic=label, reason="Topic isn't in this course's list"))
            continue
        evidence = raw.evidence.strip().strip('"')
        if len(evidence) < 3 or _norm(evidence) not in source:
            rejected.append(RejectedItem(topic=label, reason="Evidence wasn't found in your text"))
            continue
        if topic.id in seen:
            continue
        seen.add(topic.id)
        items.append(DraftItem(topic_id=topic.id, topic_name=topic.name, course_id=course.id,
                               course_code=course.code, level=raw.level, evidence=evidence))
    return items, rejected


def draft_out(d: LearningProfileDraft) -> DraftOut:
    return DraftOut(
        id=d.id, status=d.status, provider=d.provider, model=d.model, prompt_version=d.prompt_version,
        items=[DraftItem(**i) for i in d.result.get("items", [])],
        rejected=[RejectedItem(**r) for r in d.result.get("rejected", [])],
        summary=d.result.get("summary"), created_at=d.created_at,
    )


def create_draft(db: Session, profile: Profile, body: DraftCreate) -> LearningProfileDraft:
    settings = get_settings()
    enrolled = {e.course_id for e in profile.enrollments}
    course_ids = list(dict.fromkeys(body.course_ids))
    if not set(course_ids) <= enrolled:
        raise bad_request("unknown_course", "Describe topics only for courses you've added")

    since = datetime.now(UTC) - timedelta(hours=1)
    recent = db.scalar(select(func.count()).select_from(LearningProfileDraft).where(
        LearningProfileDraft.profile_id == profile.id, LearningProfileDraft.created_at >= since))
    if recent >= settings.ai_drafts_per_hour:
        raise AppError(429, "rate_limited", "You've generated several profiles recently. "
                       "Try again later or enter ratings manually.")

    courses = list(db.scalars(select(Course).where(Course.id.in_(course_ids)).order_by(Course.code)))
    topics = list(db.scalars(select(Topic).where(Topic.course_id.in_(course_ids)).order_by(Topic.position)))
    request = ExtractionRequest(
        text=body.text,
        courses=[CourseTopics(c.id, c.code, c.title, [t.name for t in topics if t.course_id == c.id])
                 for c in courses],
    )
    extractor = get_extractor(settings)
    try:
        result = extractor.extract(request)
    except ExtractionError as exc:
        raise AppError(503, "ai_unavailable", f"{exc}. You can enter your ratings manually.") from exc

    items, rejected = validate_extraction(result, courses, topics, body.text)
    draft = LearningProfileDraft(
        profile_id=profile.id, raw_text=body.text, course_ids=course_ids,
        result={"items": [i.model_dump() for i in items], "rejected": [r.model_dump() for r in rejected],
                "summary": result.summary},
        provider=extractor.name, model=extractor.model, prompt_version=PROMPT_VERSION,
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


def get_own_draft(db: Session, profile: Profile, draft_id: uuid.UUID) -> LearningProfileDraft:
    draft = db.get(LearningProfileDraft, draft_id)
    if draft is None or draft.profile_id != profile.id:
        raise not_found("Draft")
    return draft


def confirm_draft(db: Session, profile: Profile, draft_id: uuid.UUID, ratings: list[TopicRatingIn]) -> Profile:
    draft = get_own_draft(db, profile, draft_id)
    if draft.status != "pending":
        raise conflict("draft_not_pending", "This draft was already used")
    proposed = {i["topic_id"]: i["level"] for i in draft.result.get("items", [])}
    # Keep existing ratings in courses the draft didn't cover; replace the rest with the confirmed list.
    covered = set(draft.course_ids)
    topic_course = {t.id: t.course_id for t in db.scalars(select(Topic).where(
        Topic.id.in_({t.topic_id for t in profile.topics})))}
    kept = [TopicRatingIn(topic_id=t.topic_id, level=t.level) for t in profile.topics
            if topic_course.get(t.topic_id) not in covered]
    confirmed_ids = {r.topic_id for r in ratings}
    merged = [*[k for k in kept if k.topic_id not in confirmed_ids], *ratings]
    set_topics(db, profile, merged, source="self", ai_levels=proposed)
    draft.status = "confirmed"
    draft.confirmed_at = datetime.now(UTC)
    db.commit()
    db.refresh(profile)
    return profile
