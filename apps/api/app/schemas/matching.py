from __future__ import annotations

from pydantic import BaseModel

from .common import ApiModel, CourseBrief, Slot
from .profile import PublicProfile


class ComponentOut(BaseModel):
    name: str
    label: str
    score: float
    weight: float
    explanation: str


class TopicHelp(BaseModel):
    course_code: str
    topic_name: str


class MatchOut(ApiModel):
    student: PublicProfile
    score: float
    percent: int
    config_version: str
    components: list[ComponentOut]  # reliability is excluded: it ranks but is never shown
    reasons: list[str]
    shared_courses: list[CourseBrief]
    overlapping_slots: list[Slot]
    overlap_minutes: int
    you_can_help: list[TopicHelp]
    they_can_help: list[TopicHelp]
    connection_status: str | None = None
    connection_id: str | None = None


class MatchList(BaseModel):
    items: list[MatchOut]
    total: int
    course_id: str | None
