"""Synthetic UW students for development, demos and benchmarks. No real student data."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .models import (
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

UW = "uw"

_COURSES: list[tuple[str, str, list[str]]] = [
    ("CSE 121", "Introduction to Computer Programming I",
     ["Variables and expressions", "Conditionals", "Loops", "Methods and parameters", "Arrays", "Debugging"]),
    ("CSE 122", "Introduction to Computer Programming II",
     ["ArrayLists", "File I/O", "Objects and classes", "Interfaces", "Maps and sets", "Stacks and queues"]),
    ("CSE 123", "Introduction to Computer Programming III",
     ["Recursion", "Linked lists", "Binary trees", "Inheritance", "Polymorphism", "Runtime analysis"]),
    ("INFO 200", "Intellectual Foundations of Informatics",
     ["Information models", "Classification", "User research", "Research methods", "Information ethics"]),
    ("INFO 201", "Technical Foundations of Informatics",
     ["R basics", "Data frames", "dplyr", "Data visualization", "Git and GitHub", "Web APIs"]),
    ("INFO 340", "Client-Side Development",
     ["HTML and CSS", "JavaScript", "The DOM", "React components", "React state", "Accessibility"]),
    ("STAT 311", "Elements of Statistical Methods",
     ["Probability", "Distributions", "Confidence intervals", "Hypothesis testing", "Linear regression"]),
    ("MATH 126", "Calculus with Analytic Geometry III",
     ["Taylor series", "Vectors", "Parametric curves", "Partial derivatives", "Multiple integrals"]),
]


def _slug(text: str) -> str:
    return "".join(ch if ch.isalnum() else "-" for ch in text.lower()).strip("-").replace("--", "-")


def uw_catalog() -> Catalog:
    courses = {}
    for code, title, topics in _COURSES:
        cid = "uw-" + _slug(code)
        courses[cid] = Course(id=cid, code=code, title=title,
                              topics={_slug(t): t for t in topics})
    return Catalog(courses=courses)


_FIRST = ["Aisha", "Ben", "Camila", "Daniel", "Elena", "Farhan", "Grace", "Hiro", "Isabel", "Jamal",
          "Kai", "Lena", "Marcus", "Nadia", "Omar", "Priya", "Quinn", "Rosa", "Sam", "Tara",
          "Uma", "Victor", "Wen", "Ximena", "Yusuf", "Zoe", "Arjun", "Bella", "Chen", "Diego"]
_LAST = ["Nguyen", "Patel", "Kim", "Garcia", "Johnson", "Chen", "Singh", "Lopez", "Tanaka", "Ali",
         "Martinez", "Wong", "Brown", "Haddad", "Park", "Okafor", "Rivera", "Liu", "Davis", "Shah"]


def _random_slots(rng: random.Random, n: int) -> tuple[TimeSlot, ...]:
    slots = []
    for _ in range(n):
        day = rng.randrange(7)
        start = rng.randrange(8 * 2, 20 * 2) * 30  # 8:00 am .. 7:30 pm, half-hour aligned
        length = rng.choice([60, 90, 120, 150, 180])
        slots.append(TimeSlot(weekday=day, start_min=start, end_min=min(start + length, 22 * 60)))
    return tuple(slots)


def _random_student(rng: random.Random, sid: str, catalog: Catalog) -> Student:
    course_ids = rng.sample(sorted(catalog.courses), rng.randint(2, 4))
    courses = {c: rng.choice(list(Goal)) for c in course_ids}
    topics = []
    for c in course_ids:
        for t in rng.sample(catalog.course_topics(c), k=rng.randint(2, 4)):
            topics.append(TopicRating(course_id=c, topic_id=t, level=rng.randint(1, 5)))
    scheduled = rng.randint(0, 12)
    return Student(
        id=sid,
        university_id=UW,
        display_name=f"{rng.choice(_FIRST)} {rng.choice(_LAST)}",
        courses=courses,
        availability=_random_slots(rng, rng.randint(3, 6)),
        topics=tuple(topics),
        environments=frozenset(rng.sample(list(StudyEnvironment), rng.randint(1, 3))),
        group_preference=rng.choice(list(GroupPreference)),
        preferred_group_size=rng.randint(2, 5),
        attendance=Attendance(attended=rng.randint(0, scheduled), scheduled=scheduled),
    )


def _planted_pair(rng: random.Random, ida: str, idb: str, catalog: Catalog) -> tuple[Student, Student]:
    """Two students built to be a strong match: shared courses and times, mirrored strengths."""
    course_ids = rng.sample(sorted(catalog.courses), 2)
    goals = {c: rng.choice(list(Goal)) for c in course_ids}
    shared_slots = _random_slots(rng, 3)
    ta, tb = [], []
    for c in course_ids:
        topics = rng.sample(catalog.course_topics(c), 4)
        for i, t in enumerate(topics):
            hi, lo = rng.choice([4, 5]), rng.choice([1, 2])
            a_level, b_level = (hi, lo) if i % 2 == 0 else (lo, hi)
            ta.append(TopicRating(course_id=c, topic_id=t, level=a_level))
            tb.append(TopicRating(course_id=c, topic_id=t, level=b_level))
    envs = frozenset(rng.sample(list(StudyEnvironment), 2))
    size = rng.randint(3, 4)

    def build(sid: str, topics: list[TopicRating]) -> Student:
        return Student(
            id=sid, university_id=UW,
            display_name=f"{rng.choice(_FIRST)} {rng.choice(_LAST)}",
            courses=goals, availability=shared_slots + _random_slots(rng, 1),
            topics=tuple(topics), environments=envs,
            group_preference=GroupPreference.EITHER, preferred_group_size=size,
            attendance=Attendance(attended=8, scheduled=9),
        )

    return build(ida, ta), build(idb, tb)


@dataclass
class Population:
    students: list[Student]
    planted_pairs: list[tuple[str, str]]
    catalog: Catalog


def generate_population(n_random: int = 240, n_planted_pairs: int = 30, seed: int = 7) -> Population:
    rng = random.Random(seed)
    catalog = uw_catalog()
    students = [_random_student(rng, f"s{i:04d}", catalog) for i in range(n_random)]
    pairs = []
    for i in range(n_planted_pairs):
        a, b = _planted_pair(rng, f"p{i:03d}a", f"p{i:03d}b", catalog)
        students += [a, b]
        pairs.append((a.id, b.id))
    return Population(students, pairs, catalog)
