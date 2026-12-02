"""Provider-agnostic interface for learning-profile extraction.

The rest of the app depends only on `LearningProfileExtractor`, never on a vendor SDK.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from pydantic import BaseModel, Field

PROMPT_VERSION = "lp-2026-12-01"


@dataclass(frozen=True)
class CourseTopics:
    course_id: str
    code: str
    title: str
    topics: list[str]  # display names, the canonical list the model must choose from


@dataclass(frozen=True)
class ExtractionRequest:
    text: str
    courses: list[CourseTopics] = field(default_factory=list)


class ExtractedTopic(BaseModel):
    course_code: str = Field(description="Course code exactly as listed, e.g. 'CSE 123'")
    topic: str = Field(description="Topic name exactly as listed for that course")
    level: int = Field(ge=1, le=5, description="1 = struggling, 3 = okay, 5 = strong")
    evidence: str = Field(description="Short quote copied verbatim from the student's text")


class ExtractionResult(BaseModel):
    topics: list[ExtractedTopic]
    summary: str | None = Field(default=None, description="One sentence on the student's goals, from their text")


class ExtractionError(Exception):
    """Provider failed or timed out; the caller offers manual entry instead."""


class LearningProfileExtractor(Protocol):
    name: str
    model: str | None

    def extract(self, request: ExtractionRequest) -> ExtractionResult: ...
