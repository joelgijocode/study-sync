from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from .common import ApiModel
from .social import PersonBrief


class NotificationOut(ApiModel):
    id: uuid.UUID
    kind: str
    title: str
    body: str | None
    link: str | None
    read: bool
    created_at: datetime


class NotificationList(BaseModel):
    items: list[NotificationOut]
    unread: int


class MarkRead(BaseModel):
    ids: list[uuid.UUID] | None = Field(default=None, description="Omit to mark everything read")


class SessionCreate(BaseModel):
    title: str = Field(min_length=2, max_length=100)
    starts_at: datetime
    ends_at: datetime
    mode: Literal["in_person", "online"] = "in_person"
    location: str | None = Field(default=None, max_length=200)
    agenda: str | None = Field(default=None, max_length=1000)


class SessionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=100)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    mode: Literal["in_person", "online"] | None = None
    location: str | None = Field(default=None, max_length=200)
    agenda: str | None = Field(default=None, max_length=1000)
    cancel: bool = False


class RsvpIn(BaseModel):
    status: Literal["going", "maybe", "not_going"]


class FeedbackIn(BaseModel):
    profile_id: uuid.UUID
    helpful: bool


class FeedbackBatch(BaseModel):
    items: list[FeedbackIn] = Field(min_length=1, max_length=5)


class AttendeeOut(BaseModel):
    profile: PersonBrief
    rsvp: str | None
    checked_in: bool


class SessionOut(BaseModel):
    id: uuid.UUID
    group_id: uuid.UUID
    group_name: str
    course_code: str
    title: str
    starts_at: datetime
    ends_at: datetime
    mode: str
    location: str | None
    agenda: str | None
    cancelled: bool
    is_creator: bool
    status: Literal["upcoming", "live", "ended", "cancelled"]
    my_rsvp: str | None
    my_checked_in: bool
    can_check_in: bool
    going_count: int
    attendees: list[AttendeeOut]
    to_rate: list[PersonBrief]
