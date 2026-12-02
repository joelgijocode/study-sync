"""Deterministic keyword extractor.

Used in tests, in local development, and in production when no LLM is configured.
It only rates topics the student names explicitly, and its evidence is the clause
that names them, so it can never invent data.
"""

from __future__ import annotations

import re

from .base import ExtractedTopic, ExtractionRequest, ExtractionResult

STRONG = ("good at", "great at", "strong", "comfortable", "confident", "understand", "easy for me",
          "enjoy", "solid", "can help", "know ", "got the hang", "pretty good")
WEAK = ("struggle", "struggling", "confus", "hard", "difficult", "lost", "weak", "need help", "trouble",
        "don't get", "dont get", "don't understand", "dont understand", "not good", "stuck", "behind")
INTENSIFIERS = ("really", "very", "super", "completely", "totally", "extremely")

_CLAUSE_SPLIT = re.compile(r"(?<=[.!?;\n])\s+|,\s*(?:but|while|whereas|although)\s+|\s+but\s+", re.IGNORECASE)


def _clauses(text: str) -> list[str]:
    return [c.strip() for c in _CLAUSE_SPLIT.split(text) if c and c.strip()]


def _aliases(name: str) -> list[str]:
    base = name.lower()
    out = {base}
    if base.endswith("s") and len(base) > 4:
        out.add(base[:-1])
    for part in re.split(r"\s+and\s+|\s*/\s*", base):
        if len(part) > 3:
            out.add(part)
    return sorted(out, key=len, reverse=True)


def _rate(clause: str) -> int | None:
    low = clause.lower()
    weak = any(w in low for w in WEAK)
    strong = any(s in low for s in STRONG) and not weak
    if not (weak or strong):
        return None
    intense = any(i in low for i in INTENSIFIERS)
    if weak:
        return 1 if intense else 2
    return 5 if intense else 4


class HeuristicExtractor:
    name = "heuristic"
    model: str | None = None

    def extract(self, request: ExtractionRequest) -> ExtractionResult:
        found: dict[tuple[str, str], ExtractedTopic] = {}
        for clause in _clauses(request.text):
            low = clause.lower()
            level = _rate(clause)
            if level is None:
                continue
            for course in request.courses:
                for topic in course.topics:
                    if (course.code, topic) in found:
                        continue
                    if any(re.search(rf"\b{re.escape(a)}\b", low) for a in _aliases(topic)):
                        found[(course.code, topic)] = ExtractedTopic(
                            course_code=course.code, topic=topic, level=level, evidence=clause[:300])
        return ExtractionResult(topics=list(found.values()), summary=None)
