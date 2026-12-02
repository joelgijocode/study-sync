"""Benchmarks on synthetic data. Run: python -m studysync_matching.benchmark"""

from __future__ import annotations

import time
from dataclasses import dataclass

from .grouping import baseline_groups, form_groups
from .scoring import rank_matches
from .synthetic import generate_population


@dataclass
class RecoveryReport:
    students: int
    planted_pairs: int
    recall_at_5: float
    mean_partner_rank: float


def planted_pair_recovery(n_random: int = 240, n_pairs: int = 30, seed: int = 7, k: int = 5) -> RecoveryReport:
    """How often each planted partner appears in the other's top-k matches."""
    pop = generate_population(n_random, n_pairs, seed)
    by_id = {s.id: s for s in pop.students}
    hits, ranks = 0, []
    for a_id, b_id in pop.planted_pairs:
        for me, partner in ((a_id, b_id), (b_id, a_id)):
            ranked = [r.candidate_id for r in rank_matches(by_id[me], pop.students, catalog=pop.catalog)]
            rank = ranked.index(partner) + 1
            ranks.append(rank)
            hits += rank <= k
    return RecoveryReport(len(pop.students), len(pop.planted_pairs), hits / len(ranks), sum(ranks) / len(ranks))


@dataclass
class GroupingReport:
    course: str
    pool_size: int
    optimized_mean: float
    baseline_mean: float
    optimized_worst: float
    baseline_worst: float
    optimized_violations: int
    baseline_violations: int
    seconds: float


def grouping_comparison(seed: int = 7) -> list[GroupingReport]:
    pop = generate_population(240, 30, seed)
    reports = []
    for cid, course in sorted(pop.catalog.courses.items()):
        t0 = time.monotonic()
        opt = form_groups(pop.students, cid, catalog=pop.catalog)
        elapsed = time.monotonic() - t0
        base = baseline_groups(pop.students, cid, catalog=pop.catalog)
        if not opt.groups:
            continue
        reports.append(GroupingReport(
            course.code, sum(len(g.member_ids) for g in opt.groups),
            opt.mean_quality, base.mean_quality, opt.worst_quality, base.worst_quality,
            sum(len(g.quality.violations) for g in opt.groups),
            sum(len(g.quality.violations) for g in base.groups),
            elapsed,
        ))
    return reports


def main() -> None:
    r = planted_pair_recovery()
    print(f"Planted-pair recovery: {r.students} students, {r.planted_pairs} planted pairs")
    print(f"  recall@5 = {r.recall_at_5:.1%}   mean partner rank = {r.mean_partner_rank:.2f}\n")
    print(f"{'Course':<10}{'Pool':>5}{'Mean Q opt':>12}{'base':>7}{'Worst Q opt':>13}{'base':>7}"
          f"{'Violations opt':>16}{'base':>6}{'Secs':>7}")
    for g in grouping_comparison():
        print(f"{g.course:<10}{g.pool_size:>5}{g.optimized_mean:>12.3f}{g.baseline_mean:>7.3f}"
              f"{g.optimized_worst:>13.3f}{g.baseline_worst:>7.3f}"
              f"{g.optimized_violations:>16}{g.baseline_violations:>6}{g.seconds:>7.2f}")


if __name__ == "__main__":
    main()
