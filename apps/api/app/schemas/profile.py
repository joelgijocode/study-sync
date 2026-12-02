from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import Field, field_validator

from .common import ApiModel, CourseBrief, Environment, Goal, GroupPreference, Slot, Year


class EnrollmentIn(ApiModel):
    course_id: str
    goal: Goal


class EnrollmentOut(ApiModel):
    course: CourseBrief
    goal: Goal


class TopicRatingIn(ApiModel):
    topic_id: str
    level: int = Field(ge=1, le=5)


class TopicRatingOut(ApiModel):
    topic_id: str
    topic_name: str
    course_id: str
    course_code: str
    level: int
    source: str


class ProfileUpdate(ApiModel):
    university_id: str | None = None
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    major: str | None = Field(default=None, max_length=120)
    year: Year | None = None
    bio: str | None = Field(default=None, max_length=500)
    group_preference: GroupPreference | None = None
    preferred_group_size: int | None = Field(default=None, ge=2, le=5)
    environments: list[Environment] | None = Field(default=None, max_length=5)
    discoverable: bool | None = None

    @field_validator("display_name", "major", "bio")
    @classmethod
    def _strip(cls, v: str | None) -> str | None:
        return v.strip() if isinstance(v, str) else v


class OnboardingState(ApiModel):
    has_basics: bool
    has_courses: bool
    has_availability: bool
    has_preferences: bool
    has_learning_profile: bool
    completed: bool


class MeOut(ApiModel):
    id: uuid.UUID
    email: str | None
    university_id: str | None
    display_name: str
    major: str | None
    year: Year | None
    bio: str | None
    group_preference: GroupPreference
    preferred_group_size: int
    environments: list[Environment]
    discoverable: bool
    onboarding_completed_at: datetime | None
    courses: list[EnrollmentOut]
    availability: list[Slot]
    topics: list[TopicRatingOut]
    onboarding: OnboardingState


class PublicProfile(ApiModel):
    """What other students may see. Never includes reliability, email or weak topics."""

    id: uuid.UUID
    display_name: str
    major: str | None
    year: Year | None
    bio: str | None
    group_preference: GroupPreference
    preferred_group_size: int
    environments: list[Environment]
    courses: list[CourseBrief]
    strengths: list[str]
