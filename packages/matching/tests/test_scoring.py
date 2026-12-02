"""Properties, filters, golden examples and ranking.

Property tests use seeded random populations (Hypothesis is not a dependency)."""

import random

import pytest
from conftest import CSE123, INFO340, make_student, rating, slot

from studysync_matching import (
    Component,
    FilterReason,
    Goal,
    GroupPreference,
    MatchingConfig,
    StudyEnvironment,
    TimeSlot,
    Weights,
    hard_filter,
    rank_matches,
    score_pair,
)
from studysync_matching.synthetic import generate_population


@pytest.fixture(scope="module")
def population():
    return generate_population(n_random=80, n_planted_pairs=10, seed=11)


def test_symmetry_and_bounds(population):
    rng = random.Random(1)
    students = population.students
    for _ in range(400):
        a, b = rng.sample(students, 2)
        ab, ba = score_pair(a, b, catalog=population.catalog), score_pair(b, a, catalog=population.catalog)
        assert ab.score == pytest.approx(ba.score)
        assert 0.0 <= ab.score <= 1.0
        for x, y in zip(ab.components, ba.components, strict=True):
            assert x.name == y.name
            assert 0.0 <= x.score <= 1.0
            assert x.score == pytest.approx(y.score)
        # perspectives swap
        assert {t.topic_id for t in ab.you_can_help} == {t.topic_id for t in ba.they_can_help}


def test_more_availability_never_lowers_score(population):
    rng = random.Random(2)
    for _ in range(150):
        a, b = rng.sample(population.students, 2)
        extra = TimeSlot(weekday=rng.randrange(7), start_min=rng.randrange(0, 20) * 60, end_min=23 * 60)
        b_more = b.model_copy(update={"availability": (*b.availability, extra)})
        before = score_pair(a, b)
        after = score_pair(a, b_more)
        assert after.component(Component.SCHEDULE).score >= before.component(Component.SCHEDULE).score
        assert after.score >= before.score - 1e-12


def test_better_attendance_never_lowers_score():
    from studysync_matching import Attendance
    a = make_student("a")
    for scheduled in range(0, 10):
        for attended in range(0, scheduled):
            low = make_student("b", attendance=Attendance(attended=attended, scheduled=scheduled))
            high = make_student("b", attendance=Attendance(attended=attended + 1, scheduled=scheduled))
            assert score_pair(a, high).score >= score_pair(a, low).score


def test_adding_complementary_topic_raises_score(catalog):
    a = make_student("a", topics=(rating("recursion", 5),))
    b = make_student("b", topics=(rating("recursion", 1),))
    a2 = make_student("a", topics=(rating("recursion", 5), rating("oop", 1)))
    b2 = make_student("b", topics=(rating("recursion", 1), rating("oop", 5)))
    assert score_pair(a2, b2, catalog=catalog).score > score_pair(a, b, catalog=catalog).score


def test_zero_overlap_everything():
    a = make_student("a", availability=(), environments=frozenset(), topics=())
    b = make_student("b", availability=(), environments=frozenset(), topics=(), courses={INFO340: Goal.PASS})
    r = score_pair(a, b)
    assert r.component(Component.SCHEDULE).score == 0
    assert r.component(Component.SHARED_COURSES).score == 0
    assert r.component(Component.GOALS).score == 0
    assert r.component(Component.COMPLEMENTARITY).score == 0
    assert 0 <= r.score <= 1


def test_golden_example(catalog):
    """A fully hand-computed pair. Changing default weights or formulas must update this test."""
    a = make_student(
        "a",
        courses={CSE123: Goal.MASTERY, INFO340: Goal.SOLID},
        availability=(slot(1, 15, 17), slot(3, 18, 19)),
        topics=(rating("recursion", 5), rating("oop", 2), rating("trees", 4)),
        environments=frozenset({StudyEnvironment.QUIET_LIBRARY, StudyEnvironment.ONLINE}),
        preferred_group_size=4,
    )
    b = make_student(
        "b",
        courses={CSE123: Goal.SOLID, INFO340: Goal.SOLID, "uw-stat-311": Goal.PASS},
        availability=(slot(1, 16, 18), slot(3, 18, 20)),
        topics=(rating("recursion", 1), rating("oop", 5), rating("trees", 3)),
        environments=frozenset({StudyEnvironment.QUIET_LIBRARY}),
        preferred_group_size=3,
    )
    r = score_pair(a, b, catalog=catalog)
    expected = {
        Component.SCHEDULE: 120 / 180,                 # Tue 4-5 pm + Thu 6-7 pm
        Component.COMPLEMENTARITY: 2 / 3,              # 1 each way, K = 3
        Component.SHARED_COURSES: 2 / 2,
        Component.GOALS: (0.5 + 1.0) / 2,
        Component.RELIABILITY: 0.8,                    # both new: neutral prior
        Component.PREFERENCES: 0.5 * 0.5 + 0.5 * (1 - 1 / 3),
    }
    for name, value in expected.items():
        assert r.component(name).score == pytest.approx(value), name
    total = (0.25 * 120 / 180 + 0.20 * 2 / 3 + 0.15 * 1 + 0.15 * 0.75 + 0.15 * 0.8
             + 0.10 * (0.25 + 1 / 3))
    assert r.score == pytest.approx(total)
    assert r.percent == 74
    assert [catalog.course_code(c) for c in r.shared_courses] == ["CSE 123", "INFO 340"]
    assert r.component(Component.SCHEDULE).explanation == (
        "You have 2 hours of overlapping availability each week, "
        "including Tue 4:00 pm–5:00 pm and Thu 6:00 pm–7:00 pm."
    )
    assert r.component(Component.GOALS).explanation == (
        "Your goals match in 1 of 2 shared courses; in CSE 123 you're aiming for mastery "
        "and they're aiming for solid understanding."
    )


def test_weights_are_configurable():
    a = make_student("a", availability=(slot(0, 9, 12),))
    b = make_student("b", availability=(slot(0, 9, 12),))
    only_schedule = MatchingConfig(version="test", weights=Weights(
        schedule=1, complementarity=0, shared_courses=0, goals=0, reliability=0, preferences=0))
    r = score_pair(a, b, only_schedule)
    assert r.score == 1.0 and r.config_version == "test"


@pytest.mark.parametrize(
    ("b_kwargs", "reason"),
    [
        ({"university_id": "other"}, FilterReason.DIFFERENT_UNIVERSITY),
        ({"courses": {INFO340: Goal.PASS}}, FilterReason.NO_SHARED_COURSE),
        ({"discoverable": False}, FilterReason.NOT_DISCOVERABLE),
        ({"blocked": frozenset({"a"})}, FilterReason.BLOCKED),
        ({"group_preference": GroupPreference.GROUP}, FilterReason.INCOMPATIBLE_GROUP_PREFERENCE),
    ],
)
def test_hard_filters(b_kwargs, reason):
    a = make_student("a", group_preference=GroupPreference.PARTNER)
    b = make_student("b", **b_kwargs)
    assert hard_filter(a, b) == reason


def test_hard_filter_self_and_course_and_either():
    a = make_student("a")
    assert hard_filter(a, a) == FilterReason.SELF
    b = make_student("b", group_preference=GroupPreference.GROUP)
    assert hard_filter(a, b) is None  # EITHER is compatible with anything
    assert hard_filter(a, b, course_id=INFO340) == FilterReason.NOT_IN_COURSE
    assert hard_filter(a, b, course_id=CSE123) is None


def test_rank_matches_orders_filters_and_limits(catalog):
    viewer = make_student("v", topics=(rating("recursion", 5), rating("oop", 1)),
                          availability=(slot(1, 15, 18),))
    great = make_student("great", topics=(rating("recursion", 1), rating("oop", 5)),
                         availability=(slot(1, 15, 18),))
    okay = make_student("okay", availability=(slot(1, 16, 17),))
    hidden = make_student("hidden", discoverable=False, availability=(slot(1, 15, 18),))
    elsewhere = make_student("elsewhere", university_id="wsu")
    ranked = rank_matches(viewer, [okay, hidden, great, elsewhere, viewer], catalog=catalog)
    assert [r.candidate_id for r in ranked] == ["great", "okay"]
    assert rank_matches(viewer, [okay, great], limit=1)[0].candidate_id == "great"


def test_top_reasons_are_grounded_and_ordered_by_contribution(catalog):
    a = make_student("a", topics=(rating("recursion", 5), rating("oop", 1)))
    b = make_student("b", topics=(rating("recursion", 1), rating("oop", 5)))
    r = score_pair(a, b, catalog=catalog)
    reasons = r.top_reasons(n=6)
    public = {c.explanation: c for c in r.public_components()}
    assert all(text in public for text in reasons)  # every reason is a real component explanation
    w = {"schedule": .25, "complementarity": .2, "shared_courses": .15, "goals": .15, "preferences": .1}
    contrib = [w[public[t].name.value] * public[t].score for t in reasons]
    assert contrib == sorted(contrib, reverse=True)
    assert any("recursion" in t for t in reasons)
    assert len(r.top_reasons()) == 3


def test_planted_pairs_found_in_top_five(population):
    by_id = {s.id: s for s in population.students}
    for a_id, b_id in population.planted_pairs:
        top = [r.candidate_id for r in rank_matches(by_id[a_id], population.students,
                                                     catalog=population.catalog, limit=5)]
        assert b_id in top
