"""Hard filters, pairwise scoring and ranking."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum

from . import components as c
from .config import DEFAULT_CONFIG, MatchingConfig
from .models import Catalog, GroupPreference, Student, TimeSlot

EMPTY_CATALOG = Catalog()


class FilterReason(StrEnum):
    SELF = "self"
    DIFFERENT_UNIVERSITY = "different_university"
    NO_SHARED_COURSE = "no_shared_course"
    NOT_IN_COURSE = "not_in_course"
    NOT_DISCOVERABLE = "not_discoverable"
    BLOCKED = "blocked"
    INCOMPATIBLE_GROUP_PREFERENCE = "incompatible_group_preference"


def hard_filter(a: Student, b: Student, course_id: str | None = None) -> FilterReason | None:
    """Return why `b` can't be shown to `a`, or None if they're eligible."""
    if a.id == b.id:
        return FilterReason.SELF
    if a.university_id != b.university_id:
        return FilterReason.DIFFERENT_UNIVERSITY
    if not set(a.courses) & set(b.courses):
        return FilterReason.NO_SHARED_COURSE
    if course_id is not None and (course_id not in a.courses or course_id not in b.courses):
        return FilterReason.NOT_IN_COURSE
    if not (a.discoverable and b.discoverable):
        return FilterReason.NOT_DISCOVERABLE
    if b.id in a.blocked or a.id in b.blocked:
        return FilterReason.BLOCKED
    prefs = {a.group_preference, b.group_preference}
    if prefs == {GroupPreference.PARTNER, GroupPreference.GROUP}:
        return FilterReason.INCOMPATIBLE_GROUP_PREFERENCE
    return None


@dataclass
class MatchResult:
    viewer_id: str
    candidate_id: str
    score: float
    config_version: str
    components: list[c.ComponentResult]
    shared_courses: list[str] = field(default_factory=list)
    overlapping_blocks: list[TimeSlot] = field(default_factory=list)
    you_can_help: list[c.TopicRef] = field(default_factory=list)
    they_can_help: list[c.TopicRef] = field(default_factory=list)

    @property
    def percent(self) -> int:
        return round(self.score * 100)

    def component(self, name: c.Component) -> c.ComponentResult:
        return next(x for x in self.components if x.name == name)

    def public_components(self) -> list[c.ComponentResult]:
        """Components safe to show the viewer (private scores removed)."""
        return [x for x in self.components if not x.private]

    def top_reasons(self, cfg: MatchingConfig = DEFAULT_CONFIG, n: int = 3) -> list[str]:
        """Explanations of the public components contributing most to the score."""
        w = cfg.weights.model_dump()
        ranked = sorted(self.public_components(), key=lambda x: -w[x.name.value] * x.score)
        return [x.explanation for x in ranked[:n] if x.score > 0]


def score_pair(
    a: Student,
    b: Student,
    cfg: MatchingConfig = DEFAULT_CONFIG,
    catalog: Catalog = EMPTY_CATALOG,
) -> MatchResult:
    """Score a pair. The score is symmetric; explanations are from `a`'s point of view."""
    ev = c.Evidence()
    parts = [
        c.schedule(a, b, cfg, ev),
        c.complementarity(a, b, cfg, catalog, ev),
        c.shared_courses(a, b, catalog, ev),
        c.goals(a, b, catalog),
        c.reliability(a, b, cfg),
        c.preferences(a, b),
    ]
    w = cfg.weights.model_dump()
    total = sum(w[p.name.value] * p.score for p in parts) / cfg.weights.total()
    return MatchResult(
        viewer_id=a.id,
        candidate_id=b.id,
        score=max(0.0, min(1.0, total)),
        config_version=cfg.version,
        components=parts,
        shared_courses=ev.shared_courses,
        overlapping_blocks=ev.overlapping_blocks,
        you_can_help=ev.you_can_help,
        they_can_help=ev.they_can_help,
    )


def rank_matches(
    viewer: Student,
    candidates: Iterable[Student],
    cfg: MatchingConfig = DEFAULT_CONFIG,
    catalog: Catalog = EMPTY_CATALOG,
    course_id: str | None = None,
    limit: int | None = None,
) -> list[MatchResult]:
    """Eligible candidates, best first; ties broken by id for stable ordering."""
    results = [
        score_pair(viewer, cand, cfg, catalog)
        for cand in candidates
        if hard_filter(viewer, cand, course_id) is None
    ]
    results.sort(key=lambda r: (-r.score, r.candidate_id))
    return results[:limit] if limit is not None else results
