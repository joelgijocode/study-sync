import pytest
from conftest import CSE123, make_student, rating, slot

from studysync_matching import (
    GroupingConfig,
    baseline_groups,
    form_groups,
    suggest_members,
)
from studysync_matching.grouping import GroupEvaluator
from studysync_matching.synthetic import generate_population

FAST = GroupingConfig(time_limit_seconds=1.0)


@pytest.fixture(scope="module")
def population():
    return generate_population(n_random=120, n_planted_pairs=10, seed=5)


def busiest_course(pop):
    counts = {}
    for s in pop.students:
        for c in s.courses:
            counts[c] = counts.get(c, 0) + 1
    return max(counts, key=lambda c: (counts[c], c))


def test_everyone_placed_in_valid_sizes(population):
    cid = busiest_course(population)
    pool = {s.id for s in population.students if cid in s.courses}
    res = form_groups(population.students, cid, gcfg=FAST, catalog=population.catalog)
    placed = [m for g in res.groups for m in g.member_ids]
    assert sorted(placed) == sorted(pool) and not res.unassigned
    assert len(placed) == len(set(placed))
    assert all(3 <= len(g.member_ids) <= 5 for g in res.groups)


def test_optimized_beats_baseline(population):
    cid = busiest_course(population)
    opt = form_groups(population.students, cid, gcfg=FAST, catalog=population.catalog)
    base = baseline_groups(population.students, cid, gcfg=FAST, catalog=population.catalog)
    assert opt.objective > base.objective
    assert opt.mean_quality > base.mean_quality
    assert opt.worst_quality >= base.worst_quality
    opt_violations = sum(len(g.quality.violations) for g in opt.groups)
    base_violations = sum(len(g.quality.violations) for g in base.groups)
    assert opt_violations <= base_violations


def test_group_quality_terms():
    a = make_student("a", availability=(slot(0, 9, 12),), topics=(rating("recursion", 5),))
    b = make_student("b", availability=(slot(0, 10, 12),), topics=(rating("oop", 4),))
    c = make_student("c", availability=(slot(0, 11, 13),), topics=(rating("trees", 2),))
    ev = GroupEvaluator([a, b, c], CSE123)
    q = ev.evaluate(["a", "b", "c"])
    assert q.window == pytest.approx(60 / 180)            # Mon 11-12 only
    assert q.coverage == pytest.approx(2 / 3)             # recursion, oop strong; trees not
    assert q.c_min <= q.c_mean
    assert not q.violations
    assert q.size_penalty == pytest.approx(0.02 * 3)      # each prefers 4, group of 3


def test_group_without_shared_window_is_flagged():
    a = make_student("a", availability=(slot(0, 9, 11),))
    b = make_student("b", availability=(slot(0, 9, 11),))
    c = make_student("c", availability=(slot(4, 9, 11),))
    q = GroupEvaluator([a, b, c], CSE123).evaluate(["a", "b", "c"])
    assert "no_shared_window" in q.violations
    assert q.objective < q.quality


def test_blocked_pair_is_kept_apart():
    shared = (slot(0, 9, 12),)
    students = [make_student(f"s{i}", availability=shared) for i in range(6)]
    students[0] = make_student("s0", availability=shared, blocked=frozenset({"s1"}))
    res = form_groups(students, CSE123, gcfg=FAST)
    for g in res.groups:
        assert not {"s0", "s1"} <= set(g.member_ids)


def test_small_pool_is_unassigned():
    res = form_groups([make_student("a"), make_student("b")], CSE123)
    assert res.groups == [] and res.unassigned == ["a", "b"]


def test_deterministic(population):
    cid = busiest_course(population)
    cfg = GroupingConfig(time_limit_seconds=30)
    r1 = form_groups(population.students, cid, gcfg=cfg, catalog=population.catalog)
    r2 = form_groups(population.students, cid, gcfg=cfg, catalog=population.catalog)
    assert [g.member_ids for g in r1.groups] == [g.member_ids for g in r2.groups]


def test_suggest_members_prefers_compatible_candidate():
    members = [make_student("m1", availability=(slot(2, 13, 16),), topics=(rating("recursion", 1),)),
               make_student("m2", availability=(slot(2, 13, 16),), topics=(rating("recursion", 2),))]
    helper = make_student("helper", availability=(slot(2, 13, 16),), topics=(rating("recursion", 5),))
    busy = make_student("busy", availability=(slot(5, 8, 9),))
    out = suggest_members(["m1", "m2"], [busy, helper], members, CSE123)
    assert [cid for cid, _, _ in out] == ["helper", "busy"]
    assert out[0][2].coverage > 0 and not out[0][2].violations
