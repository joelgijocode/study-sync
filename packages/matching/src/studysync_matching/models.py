"""Input models for the matching engine.

All times are weekly-recurring wall-clock times in the university's local
timezone (UW: America/Los_Angeles). Because availability is expressed as
"Tuesday 15:00-17:00 local", DST transitions do not shift it; the API layer
converts to concrete datetimes only when scheduling a specific session.
"""

from __future__ import annotations

from enum import IntEnum, StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

MINUTES_PER_DAY = 24 * 60
WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


class Goal(IntEnum):
    """Goal for a course, ordered so that distance between goals is meaningful."""

    PASS = 0
    SOLID = 1
    MASTERY = 2

    @property
    def label(self) -> str:
        return {0: "pass", 1: "solid understanding", 2: "mastery"}[self.value]


class GroupPreference(StrEnum):
    PARTNER = "partner"
    GROUP = "group"
    EITHER = "either"


class StudyEnvironment(StrEnum):
    QUIET_LIBRARY = "quiet_library"
    GROUP_STUDY_ROOM = "group_study_room"
    CAFE = "cafe"
    ONLINE = "online"
    CAMPUS_LOUNGE = "campus_lounge"

    @property
    def label(self) -> str:
        return self.value.replace("_", " ")


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class TimeSlot(_Frozen):
    """A weekly recurring block of free time. Must not cross midnight."""

    weekday: int = Field(ge=0, le=6, description="0 = Monday")
    start_min: int = Field(ge=0, le=MINUTES_PER_DAY)
    end_min: int = Field(ge=0, le=MINUTES_PER_DAY)

    @model_validator(mode="after")
    def _check_order(self) -> TimeSlot:
        if self.end_min <= self.start_min:
            raise ValueError("end_min must be after start_min")
        return self

    @property
    def minutes(self) -> int:
        return self.end_min - self.start_min


class TopicRating(_Frozen):
    """A confirmed self-rating for one topic in one course (1 = struggling, 5 = strong)."""

    course_id: str
    topic_id: str
    level: int = Field(ge=1, le=5)


class Attendance(_Frozen):
    attended: int = Field(default=0, ge=0)
    scheduled: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _check(self) -> Attendance:
        if self.attended > self.scheduled:
            raise ValueError("attended cannot exceed scheduled")
        return self


class Student(_Frozen):
    id: str
    university_id: str
    display_name: str = ""
    courses: dict[str, Goal] = Field(default_factory=dict, description="course_id -> goal")
    availability: tuple[TimeSlot, ...] = ()
    topics: tuple[TopicRating, ...] = ()
    environments: frozenset[StudyEnvironment] = frozenset()
    group_preference: GroupPreference = GroupPreference.EITHER
    preferred_group_size: int = Field(default=4, ge=2, le=5)
    discoverable: bool = True
    blocked: frozenset[str] = frozenset()
    attendance: Attendance = Attendance()

    @model_validator(mode="after")
    def _topics_in_courses(self) -> Student:
        for t in self.topics:
            if t.course_id not in self.courses:
                raise ValueError(f"topic {t.topic_id} belongs to a course the student is not taking")
        return self

    def topic_levels(self) -> dict[tuple[str, str], int]:
        return {(t.course_id, t.topic_id): t.level for t in self.topics}


class Course(_Frozen):
    id: str
    code: str
    title: str
    topics: dict[str, str] = Field(default_factory=dict, description="topic_id -> display name")


class Catalog(_Frozen):
    """Display names for courses and topics, used only to build explanations."""

    courses: dict[str, Course] = Field(default_factory=dict)

    def course_code(self, course_id: str) -> str:
        c = self.courses.get(course_id)
        return c.code if c else course_id

    def topic_name(self, course_id: str, topic_id: str) -> str:
        c = self.courses.get(course_id)
        return c.topics.get(topic_id, topic_id) if c else topic_id

    def course_topics(self, course_id: str) -> list[str]:
        c = self.courses.get(course_id)
        return list(c.topics) if c else []
