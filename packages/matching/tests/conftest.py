from __future__ import annotations

import pytest

from studysync_matching import (
    Attendance,
    Catalog,
    Course,
    Goal,
    GroupPreference,
    Student,
    StudyEnvironment,
    TimeSlot,
    TopicRating,
)

CSE123 = "uw-cse-123"
INFO340 = "uw-info-340"


@pytest.fixture
def catalog() -> Catalog:
    return Catalog(courses={
        CSE123: Course(id=CSE123, code="CSE 123", title="Intro to Programming III",
                       topics={"recursion": "recursion", "oop": "object-oriented programming",
                               "trees": "binary trees", "runtime": "runtime analysis"}),
        INFO340: Course(id=INFO340, code="INFO 340", title="Client-Side Development",
                        topics={"react": "React", "dom": "the DOM"}),
    })


def slot(day: int, start_h: float, end_h: float) -> TimeSlot:
    return TimeSlot(weekday=day, start_min=int(start_h * 60), end_min=int(end_h * 60))


def make_student(sid: str, **kw) -> Student:
    defaults = dict(
        university_id="uw",
        courses={CSE123: Goal.MASTERY},
        availability=(slot(1, 15, 17),),
        environments=frozenset({StudyEnvironment.QUIET_LIBRARY}),
        group_preference=GroupPreference.EITHER,
        preferred_group_size=4,
        attendance=Attendance(),
    )
    defaults.update(kw)
    return Student(id=sid, **defaults)


def rating(topic: str, level: int, course: str = CSE123) -> TopicRating:
    return TopicRating(course_id=course, topic_id=topic, level=level)
