"""Study-group formation: a whole-group quality function optimized by greedy
seeding plus local search, and a naive baseline to benchmark against.

Q(G) = l1 * C_mean + l2 * C_min + l3 * W + l4 * V
  C_mean  mean pairwise compatibility
  C_min   weakest pairwise compatibility
  W       shared weekly window for all members (minutes / target, capped at 1)
  V       share of course topics where at least one member is strong
"""

from __future__ import annotations

import itertools
import math
import time
from collections.abc import Sequence
from dataclasses import dataclass

from .config import DEFAULT_CONFIG, DEFAULT_GROUPING, GroupingConfig, MatchingConfig
from .models import Catalog, Student, TimeSlot
from .schedule import common_blocks, total_minutes
from .scoring import EMPTY_CATALOG, score_pair


@dataclass(frozen=True)
class GroupQuality:
    quality: float
    c_mean: float
    c_min: float
    window: float
    coverage: float
    common_blocks: tuple[TimeSlot, ...]
    violations: tuple[str, ...]
    size_penalty: float
    violation_penalty: float

    @property
    def objective(self) -> float:
        """Quality minus soft penalties; what the optimizer maximizes."""
        return self.quality - self.size_penalty - len(self.violations) * self.violation_penalty


@dataclass
class FormedGroup:
    member_ids: list[str]
    quality: GroupQuality


@dataclass
class GroupingResult:
    groups: list[FormedGroup]
    unassigned: list[str]
    objective: float
    iterations: int = 0
    timed_out: bool = False

    @property
    def mean_quality(self) -> float:
        return sum(g.quality.quality for g in self.groups) / len(self.groups) if self.groups else 0.0

    @property
    def worst_quality(self) -> float:
        return min((g.quality.quality for g in self.groups), default=0.0)


class GroupEvaluator:
    """Caches pairwise scores and group evaluations for one course pool."""

    def __init__(
        self,
        students: Sequence[Student],
        course_id: str,
        cfg: MatchingConfig = DEFAULT_CONFIG,
        gcfg: GroupingConfig = DEFAULT_GROUPING,
        catalog: Catalog = EMPTY_CATALOG,
    ) -> None:
        self.by_id = {s.id: s for s in students}
        self.cfg, self.gcfg = cfg, gcfg
        self.pair: dict[frozenset[str], float] = {}
        self.blocked: set[frozenset[str]] = set()
        for a, b in itertools.combinations(students, 2):
            key = frozenset((a.id, b.id))
            self.pair[key] = score_pair(a, b, cfg, catalog).score
            if b.id in a.blocked or a.id in b.blocked:
                self.blocked.add(key)
        topics = catalog.course_topics(course_id) or sorted(
            {t.topic_id for s in students for t in s.topics if t.course_id == course_id}
        )
        self.topics = topics
        self.strong: dict[str, set[str]] = {
            s.id: {t.topic_id for t in s.topics
                   if t.course_id == course_id and t.level >= cfg.strong_min}
            for s in students
        }
        self._cache: dict[frozenset[str], GroupQuality] = {}

    def pair_score(self, a: str, b: str) -> float:
        return self.pair[frozenset((a, b))]

    def evaluate(self, members: Sequence[str]) -> GroupQuality:
        key = frozenset(members)
        if key in self._cache:
            return self._cache[key]
        g = self.gcfg
        pairs = [self.pair_score(x, y) for x, y in itertools.combinations(sorted(key), 2)]
        c_mean = sum(pairs) / len(pairs) if pairs else 0.0
        c_min = min(pairs) if pairs else 0.0
        blocks = common_blocks([self.by_id[m].availability for m in key], self.cfg.min_block_minutes)
        window = min(1.0, total_minutes(blocks) / self.cfg.schedule_target_minutes)
        covered = set().union(*(self.strong[m] for m in key)) & set(self.topics)
        coverage = len(covered) / len(self.topics) if self.topics else 0.0
        q = (g.lambda_mean * c_mean + g.lambda_min * c_min
             + g.lambda_window * window + g.lambda_coverage * coverage)
        q /= g.lambda_mean + g.lambda_min + g.lambda_window + g.lambda_coverage or 1.0
        violations = []
        if len(key) >= 2 and not blocks:
            violations.append("no_shared_window")
        if any(frozenset(p) in self.blocked for p in itertools.combinations(key, 2)):
            violations.append("blocked_pair")
        size_pen = g.size_penalty * sum(
            abs(len(key) - self.by_id[m].preferred_group_size) for m in key
        )
        result = GroupQuality(q, c_mean, c_min, window, coverage, tuple(blocks),
                              tuple(violations), size_pen, g.violation_penalty)
        self._cache[key] = result
        return result

    def viable_partners(self, sid: str) -> int:
        me = self.by_id[sid]
        count = 0
        for other in self.by_id.values():
            if other.id == sid:
                continue
            if self.pair_score(sid, other.id) < self.gcfg.viable_threshold:
                continue
            if common_blocks([me.availability, other.availability], self.cfg.min_block_minutes):
                count += 1
        return count


def _group_count(n: int, g: GroupingConfig) -> int:
    lo, hi = math.ceil(n / g.max_size), n // g.min_size
    return max(lo, min(hi, round(n / g.target_size)))


def _result(ev: GroupEvaluator, groups: list[list[str]], unassigned: list[str],
            iterations: int = 0, timed_out: bool = False) -> GroupingResult:
    formed = [FormedGroup(sorted(m), ev.evaluate(m)) for m in groups]
    objective = sum(f.quality.objective for f in formed) / len(formed) if formed else 0.0
    return GroupingResult(formed, sorted(unassigned), objective, iterations, timed_out)


def form_groups(
    students: Sequence[Student],
    course_id: str,
    cfg: MatchingConfig = DEFAULT_CONFIG,
    gcfg: GroupingConfig = DEFAULT_GROUPING,
    catalog: Catalog = EMPTY_CATALOG,
) -> GroupingResult:
    """Partition a course pool into groups of min_size..max_size maximizing mean group objective."""
    pool = [s for s in students if course_id in s.courses]
    ev = GroupEvaluator(pool, course_id, cfg, gcfg, catalog)
    ids = sorted(s.id for s in pool)
    if len(ids) < gcfg.min_size:
        return _result(ev, [], ids)

    k = _group_count(len(ids), gcfg)
    order = sorted(ids, key=lambda s: (ev.viable_partners(s), s))  # hardest to place first
    placed: set[str] = set()
    groups: list[list[str]] = []

    # 1-2. Seed each group with the hardest-to-place student, grow greedily to min_size.
    for _ in range(k):
        seed = next(s for s in order if s not in placed)
        group = [seed]
        placed.add(seed)
        while len(group) < gcfg.min_size:
            best = max(
                (s for s in order if s not in placed),
                key=lambda s: (ev.evaluate([*group, s]).objective, s),
            )
            group.append(best)
            placed.add(best)
        groups.append(group)

    # 3. Place everyone left where they add the most.
    for s in order:
        if s in placed:
            continue
        options = [i for i, g in enumerate(groups) if len(g) < gcfg.max_size]
        best_i = max(
            options,
            key=lambda i: (ev.evaluate([*groups[i], s]).objective - ev.evaluate(groups[i]).objective, -i),
        )
        groups[best_i].append(s)
        placed.add(s)

    # 4. Local search: moves and swaps, first improvement, until stable or out of time.
    deadline = time.monotonic() + gcfg.time_limit_seconds
    iterations, timed_out, improved = 0, False, True
    while improved:
        improved = False
        for i, j in itertools.permutations(range(len(groups)), 2):
            if time.monotonic() > deadline:
                timed_out = True
                break
            gi, gj = groups[i], groups[j]
            before = ev.evaluate(gi).objective + ev.evaluate(gj).objective
            # move one student from gi to gj
            if len(gi) > gcfg.min_size and len(gj) < gcfg.max_size:
                for s in list(gi):
                    ni, nj = [x for x in gi if x != s], [*gj, s]
                    iterations += 1
                    if ev.evaluate(ni).objective + ev.evaluate(nj).objective > before + 1e-9:
                        groups[i], groups[j] = ni, nj
                        improved = True
                        break
                if improved:
                    break
            # swap one student from each
            for s, t in itertools.product(gi, gj):
                ni = [x for x in gi if x != s] + [t]
                nj = [x for x in gj if x != t] + [s]
                iterations += 1
                if ev.evaluate(ni).objective + ev.evaluate(nj).objective > before + 1e-9:
                    groups[i], groups[j] = ni, nj
                    improved = True
                    break
            if improved:
                break
        if timed_out:
            break

    return _result(ev, groups, [], iterations, timed_out)


def baseline_groups(
    students: Sequence[Student],
    course_id: str,
    cfg: MatchingConfig = DEFAULT_CONFIG,
    gcfg: GroupingConfig = DEFAULT_GROUPING,
    catalog: Catalog = EMPTY_CATALOG,
) -> GroupingResult:
    """Naive baseline: each seed takes its top individual matches until the group is full."""
    pool = [s for s in students if course_id in s.courses]
    ev = GroupEvaluator(pool, course_id, cfg, gcfg, catalog)
    remaining = sorted(s.id for s in pool)
    if len(remaining) < gcfg.min_size:
        return _result(ev, [], remaining)
    groups: list[list[str]] = []
    while len(remaining) >= gcfg.min_size:
        seed = remaining.pop(0)
        partners = sorted(remaining, key=lambda s: (-ev.pair_score(seed, s), s))[: gcfg.target_size - 1]
        for p in partners:
            remaining.remove(p)
        groups.append([seed, *partners])
    for s in remaining:  # leftovers join the first group with room
        target = next((g for g in groups if len(g) < gcfg.max_size), None)
        if target is None:
            break
        target.append(s)
        remaining = [x for x in remaining if x != s]
    return _result(ev, groups, remaining)


def suggest_members(
    group_member_ids: Sequence[str],
    candidates: Sequence[Student],
    members: Sequence[Student],
    course_id: str,
    cfg: MatchingConfig = DEFAULT_CONFIG,
    gcfg: GroupingConfig = DEFAULT_GROUPING,
    catalog: Catalog = EMPTY_CATALOG,
    limit: int = 10,
) -> list[tuple[str, float, GroupQuality]]:
    """Rank candidates by how much they would raise an existing group's quality."""
    member_set = set(group_member_ids)
    pool = list(members) + [c for c in candidates if c.id not in member_set and course_id in c.courses]
    ev = GroupEvaluator(pool, course_id, cfg, gcfg, catalog)
    base = ev.evaluate(list(group_member_ids)).objective if len(member_set) >= 1 else 0.0
    out = []
    for cand in pool:
        if cand.id in member_set:
            continue
        q = ev.evaluate([*group_member_ids, cand.id])
        out.append((cand.id, q.objective - base, q))
    out.sort(key=lambda x: (-x[1], x[0]))
    return out[:limit]
