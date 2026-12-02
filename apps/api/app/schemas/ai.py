from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from .common import ApiModel
from .profile import TopicRatingIn


class DraftCreate(BaseModel):
    text: str = Field(min_length=20, max_length=4000)
    course_ids: list[str] = Field(min_length=1, max_length=8)


class DraftItem(BaseModel):
    topic_id: str
    topic_name: str
    course_id: str
    course_code: str
    level: int = Field(ge=1, le=5)
    evidence: str


class RejectedItem(BaseModel):
    topic: str
    reason: str


class DraftOut(ApiModel):
    id: uuid.UUID
    status: str
    provider: str
    model: str | None
    prompt_version: str
    items: list[DraftItem]
    rejected: list[RejectedItem]
    summary: str | None
    created_at: datetime


class DraftConfirm(BaseModel):
    """The student's final, possibly edited, ratings. Only these are saved."""

    ratings: list[TopicRatingIn] = Field(max_length=80)
