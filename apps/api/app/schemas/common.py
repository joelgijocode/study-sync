from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Goal = Literal["pass", "solid", "mastery"]
GroupPreference = Literal["partner", "group", "either"]
Year = Literal["freshman", "sophomore", "junior", "senior", "graduate"]
Environment = Literal["quiet_library", "group_study_room", "cafe", "online", "campus_lounge"]


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Slot(ApiModel):
    weekday: int = Field(ge=0, le=6, description="0 = Monday")
    start_min: int = Field(ge=0, le=1440, description="Minutes after local midnight")
    end_min: int = Field(ge=0, le=1440)

    @model_validator(mode="after")
    def _order(self) -> Slot:
        if self.end_min <= self.start_min:
            raise ValueError("end must be after start")
        if self.end_min - self.start_min < 30:
            raise ValueError("slots must be at least 30 minutes")
        return self


class TopicOut(ApiModel):
    id: str
    slug: str
    name: str


class CourseOut(ApiModel):
    id: str
    code: str
    title: str
    department: str
    is_verified: bool = True
    topics: list[TopicOut] = []


class CourseCreate(BaseModel):
    code: str = Field(min_length=4, max_length=16, examples=["MATH 394"])
    title: str = Field(min_length=3, max_length=120)
    topics: list[str] = Field(default_factory=list, max_length=12)

    @field_validator("topics")
    @classmethod
    def _topic_lengths(cls, v: list[str]) -> list[str]:
        cleaned = [t.strip() for t in v if t.strip()]
        if any(not 2 <= len(t) <= 60 for t in cleaned):
            raise ValueError("each topic must be 2-60 characters")
        return cleaned


class TopicCreate(BaseModel):
    name: str = Field(min_length=2, max_length=60)


class CourseBrief(ApiModel):
    id: str
    code: str
    title: str


class UniversityOut(ApiModel):
    id: str
    name: str
    short_name: str
    email_domain: str
    timezone: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: object | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody
