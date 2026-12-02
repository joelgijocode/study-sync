from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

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
    topics: list[TopicOut] = []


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
