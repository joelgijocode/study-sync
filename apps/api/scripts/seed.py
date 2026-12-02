"""Seed reference data and (optionally) synthetic demo students.

    python -m scripts.seed              # catalog + matching config only
    python -m scripts.seed --demo 80    # plus 80 synthetic UW students

All demo students are fictional (is_demo = true) and can be removed with --clear-demo.
"""

from __future__ import annotations

import argparse
import random
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select
from studysync_matching import TimeSlot
from studysync_matching.schedule import normalize

from app.data.uw_catalog import COURSES, course_id, slugify
from app.db.session import _session_factory
from app.models import AvailabilitySlot, Enrollment, GroupMember, Profile, ProfileTopic, StudyGroup
from app.services.reference_data import seed_reference_data

FIRST = ["Aisha", "Ben", "Camila", "Daniel", "Elena", "Farhan", "Grace", "Hiro", "Isabel", "Jamal", "Kai",
         "Lena", "Marcus", "Nadia", "Omar", "Priya", "Quinn", "Rosa", "Sam", "Tara", "Uma", "Victor", "Wen",
         "Ximena", "Yusuf", "Zoe", "Arjun", "Bella", "Chen", "Diego", "Emma", "Felix", "Hana", "Ivan",
         "Jasmine", "Leo", "Maya", "Noah", "Olivia", "Ravi", "Sofia", "Theo", "Vanessa", "Will"]
LAST = ["Nguyen", "Patel", "Kim", "Garcia", "Johnson", "Chen", "Singh", "Lopez", "Tanaka", "Ali", "Martinez",
        "Wong", "Brown", "Haddad", "Park", "Okafor", "Rivera", "Liu", "Davis", "Shah", "Andersen", "Mehta"]
MAJORS = {
    "INFO": ["Informatics", "Informatics", "Human Centered Design & Engineering"],
    "CSE": ["Computer Science", "Computer Engineering", "Informatics"],
    "STAT": ["Statistics", "Economics", "Informatics"],
    "MATH": ["Mathematics", "Applied Mathematics", "Pre-Engineering"],
    "ECON": ["Economics", "Business Administration"],
    "CHEM": ["Biochemistry", "Pre-Medicine", "Biology"],
    "PSYCH": ["Psychology", "Neuroscience"],
}
YEARS = ["freshman", "sophomore", "sophomore", "junior", "junior", "senior"]
ENVS = ["quiet_library", "group_study_room", "cafe", "online", "campus_lounge"]
BIOS = [
    "Trying to stay ahead of problem sets this quarter.",
    "Learn best by explaining things out loud.",
    "Prefer short focused sessions with a clear agenda.",
    "Happy to whiteboard through practice problems.",
    "Looking for a steady weekly study rhythm.",
    "Commuter student, so evenings online work best.",
    "",
]
TRACKS = [  # realistic course combinations
    ["CSE 122", "INFO 200", "MATH 125"], ["CSE 123", "INFO 201", "STAT 311"], ["INFO 340", "INFO 330", "STAT 311"],
    ["CSE 121", "MATH 124", "PSYCH 101"], ["CSE 373", "CSE 311", "MATH 208"], ["INFO 360", "INFO 380", "INFO 300"],
    ["CSE 163", "STAT 311", "INFO 370"], ["CSE 154", "INFO 340", "INFO 442"], ["ECON 200", "MATH 124", "STAT 311"],
    ["CHEM 142", "MATH 125", "PSYCH 101"], ["CSE 123", "CSE 311", "MATH 126"], ["INFO 201", "INFO 200", "ECON 200"],
]
TOPICS = {course_id(code): [slugify(t) for t in topics] for code, _, topics in COURSES}


def _slots(rng: random.Random) -> list[tuple[int, int, int]]:
    out = []
    for _ in range(rng.randint(3, 6)):
        day = rng.choice([0, 1, 2, 3, 4, 4, 5, 6])
        start = rng.choice([9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]) * 60 + rng.choice([0, 30])
        out.append((day, start, min(start + rng.choice([90, 120, 150, 180]), 22 * 60)))
    return out


def demo_id(i: int) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"studysync-demo:{i}")


def seed_demo(n: int, seed: int = 2027) -> int:
    rng = random.Random(seed)
    db = _session_factory()()
    try:
        created = 0
        for i in range(n):
            pid = demo_id(i)
            if db.get(Profile, pid):
                continue
            track = [course_id(c) for c in rng.choice(TRACKS)]
            if rng.random() < 0.35:
                track = track[:2]
            dept = track[0].split("-")[1].upper()
            p = Profile(
                id=pid, email=None, university_id="uw", is_demo=True,
                display_name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                major=rng.choice(MAJORS.get(dept, ["Undeclared"])), year=rng.choice(YEARS),
                bio=rng.choice(BIOS) or None, group_preference=rng.choice(["either", "either", "group", "partner"]),
                preferred_group_size=rng.choice([2, 3, 4, 4, 5]),
                environments=rng.sample(ENVS, rng.randint(1, 3)), discoverable=True,
                onboarding_completed_at=datetime.now(UTC),
            )
            db.add(p)
            db.flush()
            for cid in track:
                p.enrollments.append(Enrollment(profile_id=pid, course_id=cid, term="2027-winter",
                                                goal=rng.choice(["pass", "solid", "solid", "mastery"])))
                for slug in rng.sample(TOPICS[cid], rng.randint(2, 4)):
                    level = rng.choice([1, 2, 2, 3, 4, 4, 5])
                    p.topics.append(ProfileTopic(profile_id=pid, topic_id=f"{cid}:{slug}", level=level,
                                                 source="self"))
            merged = normalize(TimeSlot(weekday=d, start_min=a, end_min=b) for d, a, b in _slots(rng))
            for s in merged:
                p.availability.append(AvailabilitySlot(profile_id=pid, weekday=s.weekday,
                                                       start_min=s.start_min, end_min=s.end_min))
            created += 1
        db.commit()
        _seed_demo_groups(db, rng)
        return created
    finally:
        db.close()


def _seed_demo_groups(db, rng: random.Random) -> None:
    if db.scalar(select(StudyGroup).where(StudyGroup.name.like("%(demo)%"))):
        return
    names = {"uw-cse-123": "Recursion & trees crew", "uw-info-340": "React study hall",
             "uw-stat-311": "STAT 311 problem sets", "uw-cse-122": "CSE 122 weekly review",
             "uw-math-125": "Integration practice"}
    for cid, name in names.items():
        members = list(db.scalars(select(Enrollment.profile_id).join(Profile, Profile.id == Enrollment.profile_id)
                                  .where(Enrollment.course_id == cid, Profile.is_demo.is_(True))))
        if len(members) < 2:
            continue
        chosen = rng.sample(members, k=min(len(members), rng.randint(2, 3)))
        g = StudyGroup(course_id=cid, name=f"{name} (demo)", max_size=rng.choice([4, 5]), is_open=True,
                       created_by=chosen[0], description="A sample group created from synthetic demo data.")
        for j, pid in enumerate(chosen):
            g.members.append(GroupMember(profile_id=pid, role="owner" if j == 0 else "member"))
        db.add(g)
    db.commit()


def clear_demo() -> None:
    db = _session_factory()()
    try:
        db.execute(delete(StudyGroup).where(StudyGroup.name.like("%(demo)%")))
        db.execute(delete(Profile).where(Profile.is_demo.is_(True)))
        db.commit()
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", type=int, default=0, help="number of synthetic demo students")
    parser.add_argument("--clear-demo", action="store_true")
    args = parser.parse_args()
    db = _session_factory()()
    try:
        seed_reference_data(db)
    finally:
        db.close()
    if args.clear_demo:
        clear_demo()
        print("Removed demo data")
    if args.demo:
        print(f"Created {seed_demo(args.demo)} demo students")
    print("Reference data ready")


if __name__ == "__main__":
    main()
