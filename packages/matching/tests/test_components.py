import math

import pytest
from conftest import CSE123, INFO340, make_student, rating, slot

from studysync_matching import (
    DEFAULT_CONFIG,
    Attendance,
    Component,
    Goal,
    StudyEnvironment,
    complementarity_score,
    score_pair,
    smoothed_reliability,
)


@pytest.mark.parametrize(
    ("t_ab", "t_ba", "expected"),
    [
        (0, 0, 0.0),            # zero-denominator case
        (1, 0, 1 / 3 * 0.5),    # one-way help gets half credit
        (1, 1, 2 / 3),          # mutual help, below saturation
        (2, 1, 0.75),           # saturated, reciprocity 1/2
        (3, 0, 0.5),            # saturated, one-way
        (2, 2, 1.0),            # saturated, fully mutual
        (5, 5, 1.0),            # never above 1
    ],
)
def test_complementarity_formula(t_ab, t_ba, expected):
    assert complementarity_score(t_ab, t_ba, 3) == pytest.approx(expected)
    assert complementarity_score(t_ba, t_ab, 3) == pytest.approx(expected)


def test_complementarity_uses_actual_topics(catalog):
    a = make_student("a", topics=(rating("recursion", 5), rating("oop", 1)))
    b = make_student("b", topics=(rating("recursion", 2), rating("oop", 4)))
    r = score_pair(a, b, catalog=catalog)
    assert [t.name for t in r.you_can_help] == ["recursion"]
    assert [t.name for t in r.they_can_help] == ["object-oriented programming"]
    c = r.component(Component.COMPLEMENTARITY)
    assert c.score == pytest.approx(2 / 3)
    assert c.explanation == (
        "You can help them with recursion, while they can help you with object-oriented programming."
    )


def test_complementarity_ignores_middle_levels_and_unshared_courses(catalog):
    a = make_student("a", courses={CSE123: Goal.PASS, INFO340: Goal.PASS},
                     topics=(rating("recursion", 3), rating("react", 5, INFO340)))
    b = make_student("b", topics=(rating("recursion", 1),))
    r = score_pair(a, b, catalog=catalog)
    assert r.component(Component.COMPLEMENTARITY).score == 0.0
    assert r.you_can_help == [] and r.they_can_help == []


def test_schedule_score_caps_at_target_and_reports_blocks():
    a = make_student("a", availability=(slot(1, 15, 17), slot(3, 18, 20.5)))
    b = make_student("b", availability=(slot(1, 14, 18), slot(3, 18, 21)))
    r = score_pair(a, b)
    s = r.component(Component.SCHEDULE)
    assert s.score == 1.0  # 270 minutes > 180-minute target
    assert r.overlapping_blocks == [slot(1, 15, 17), slot(3, 18, 20.5)]
    assert s.explanation.startswith("You have 4.5 hours of overlapping availability each week")


def test_schedule_partial_credit():
    a = make_student("a", availability=(slot(0, 9, 10.5),))
    b = make_student("b", availability=(slot(0, 9, 12),))
    assert score_pair(a, b).component(Component.SCHEDULE).score == pytest.approx(90 / 180)


def test_shared_courses_divides_by_smaller_course_list():
    a = make_student("a", courses={CSE123: Goal.PASS, INFO340: Goal.PASS, "x": Goal.PASS})
    b = make_student("b", courses={CSE123: Goal.PASS})
    assert score_pair(a, b).component(Component.SHARED_COURSES).score == 1.0
    c = make_student("c", courses={CSE123: Goal.PASS, "y": Goal.PASS})
    assert score_pair(a, c).component(Component.SHARED_COURSES).score == 0.5


@pytest.mark.parametrize(("ga", "gb", "expected"),
                         [(Goal.PASS, Goal.PASS, 1.0), (Goal.PASS, Goal.SOLID, 0.5),
                          (Goal.PASS, Goal.MASTERY, 0.0)])
def test_goal_similarity(ga, gb, expected):
    a = make_student("a", courses={CSE123: ga})
    b = make_student("b", courses={CSE123: gb})
    assert score_pair(a, b).component(Component.GOALS).score == expected


def test_reliability_smoothing():
    assert smoothed_reliability(0, 0, 0.8, 5) == pytest.approx(0.8)  # new student = prior
    assert smoothed_reliability(10, 10, 0.8, 5) == pytest.approx(14 / 15)
    assert smoothed_reliability(0, 1, 0.8, 5) == pytest.approx(4 / 6)  # one miss doesn't sink you


def test_reliability_is_private_and_geometric_mean():
    a = make_student("a", attendance=Attendance(attended=10, scheduled=10))
    b = make_student("b")
    r = score_pair(a, b)
    rel = r.component(Component.RELIABILITY)
    assert rel.private
    assert rel.score == pytest.approx(math.sqrt(14 / 15 * 0.8))
    assert Component.RELIABILITY not in {c.name for c in r.public_components()}
    assert all("reliab" not in reason.lower() for reason in r.top_reasons())


def test_preferences_environment_overlap_and_size():
    env = StudyEnvironment
    a = make_student("a", environments=frozenset({env.QUIET_LIBRARY, env.ONLINE}), preferred_group_size=3)
    b = make_student("b", environments=frozenset({env.ONLINE, env.CAFE}), preferred_group_size=3)
    p = score_pair(a, b).component(Component.PREFERENCES)
    assert p.score == pytest.approx(0.5 * (1 / 3) + 0.5 * 1.0)
    assert "online" in p.explanation and "groups of 3" in p.explanation
    c = make_student("c", environments=frozenset(), preferred_group_size=5)
    d = make_student("d", environments=frozenset(), preferred_group_size=2)
    assert score_pair(c, d).component(Component.PREFERENCES).score == pytest.approx(0.25)


def test_config_rejects_bad_values():
    from pydantic import ValidationError

    from studysync_matching import MatchingConfig, Weights
    with pytest.raises(ValidationError):
        Weights(schedule=0, complementarity=0, shared_courses=0, goals=0, reliability=0, preferences=0)
    with pytest.raises(ValidationError):
        MatchingConfig(strong_min=3, weak_max=3)
    assert DEFAULT_CONFIG.weights.total() == pytest.approx(1.0)
