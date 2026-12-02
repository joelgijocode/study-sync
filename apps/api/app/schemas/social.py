from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from .common import ApiModel, CourseBrief, Slot


class PersonBrief(ApiModel):
    id: uuid.UUID
    display_name: str
    major: str | None
    year: str | None


class ConnectionCreate(BaseModel):
    addressee_id: uuid.UUID
    course_id: str | None = None
    message: str | None = Field(default=None, max_length=500)


class ConnectionUpdate(BaseModel):
    action: Literal["accept", "decline", "cancel"]


class ConnectionOut(ApiModel):
    id: uuid.UUID
    direction: Literal["incoming", "outgoing"]
    status: str
    other: PersonBrief
    course: CourseBrief | None
    message: str | None
    created_at: datetime
    responded_at: datetime | None


class GroupCreate(BaseModel):
    course_id: str
    name: str = Field(min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    max_size: int = Field(default=4, ge=3, le=5)
    is_open: bool = True


class GroupMemberOut(BaseModel):
    profile: PersonBrief
    role: str
    compatibility_percent: int | None  # with the viewer; None for the viewer themself


class GroupQualityOut(BaseModel):
    quality: float
    mean_compatibility: float
    weakest_pair: float
    shared_window: float
    topic_coverage: float
    shared_slots: list[Slot]
    warnings: list[str]


class GroupOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    course: CourseBrief
    max_size: int
    member_count: int
    is_open: bool
    is_member: bool
    my_role: str | None
    created_at: datetime


class GroupDetail(GroupOut):
    members: list[GroupMemberOut]
    quality: GroupQualityOut | None


class SuggestionOut(BaseModel):
    profile: PersonBrief
    quality_gain: float
    new_quality: float
    shared_slots_after: list[Slot]
    reason: str
