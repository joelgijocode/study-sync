from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from .social import GroupQualityOut, PersonBrief


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    due_at: datetime | None = None
    assignee_id: uuid.UUID | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    due_at: datetime | None = None
    assignee_id: uuid.UUID | None = None
    done: bool | None = None


class TaskOut(BaseModel):
    id: uuid.UUID
    group_id: uuid.UUID
    group_name: str
    course_code: str
    title: str
    due_at: datetime | None
    assignee: PersonBrief | None
    done: bool
    done_at: datetime | None
    overdue: bool
    can_delete: bool
    created_at: datetime


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=5000)


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    body: str | None = Field(default=None, min_length=1, max_length=5000)
    pinned: bool | None = None


class NoteOut(BaseModel):
    id: uuid.UUID
    title: str
    body: str
    pinned: bool
    author: PersonBrief | None
    is_author: bool
    created_at: datetime
    updated_at: datetime


class WeekPoint(BaseModel):
    week_start: datetime
    sessions: int
    hours: float


class CourseConfidence(BaseModel):
    course_code: str
    average_level: float | None
    strong_topics: int
    weak_topics: int
    rated_topics: int
    total_topics: int


class AnalyticsOut(BaseModel):
    sessions_attended: int
    hours_studied: float
    attendance_rate: float | None = Field(description="Your own check-in rate. Visible only to you.")
    sessions_scheduled: int
    study_partners: int
    groups: int
    tasks_done: int
    tasks_open: int
    weekly: list[WeekPoint]
    courses: list[CourseConfidence]
    weekly_free_minutes: int


class ProposedMember(BaseModel):
    profile: PersonBrief
    compatibility_percent: int | None
    is_you: bool


class AutoGroupOut(BaseModel):
    course_id: str
    course_code: str
    pool_size: int
    members: list[ProposedMember]
    quality: GroupQualityOut | None
    optimized_score: float | None = Field(
        description="Mean group objective (quality minus size and conflict penalties) across the course partition")
    baseline_score: float | None = Field(description="Same objective for the naive top-matches baseline")
    course_groups: int | None = Field(default=None, description="Groups the optimizer formed across the course")
    course_groups_workable: int | None = Field(
        default=None, description="Of those, groups with a shared free slot and no blocked pairs")
    baseline_groups: int | None = None
    baseline_groups_workable: int | None = None
    message: str | None = None


class AutoGroupCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    member_ids: list[uuid.UUID] = Field(min_length=1, max_length=4)

