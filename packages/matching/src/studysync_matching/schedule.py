"""Interval arithmetic over weekly recurring availability."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from functools import reduce

from .models import WEEKDAY_NAMES, TimeSlot


def normalize(slots: Iterable[TimeSlot]) -> list[TimeSlot]:
    """Sort and merge overlapping or touching slots on the same weekday."""
    ordered = sorted(slots, key=lambda s: (s.weekday, s.start_min, s.end_min))
    merged: list[TimeSlot] = []
    for s in ordered:
        last = merged[-1] if merged else None
        if last and last.weekday == s.weekday and s.start_min <= last.end_min:
            if s.end_min > last.end_min:
                merged[-1] = TimeSlot(weekday=last.weekday, start_min=last.start_min, end_min=s.end_min)
        else:
            merged.append(s)
    return merged


def intersect(a: Sequence[TimeSlot], b: Sequence[TimeSlot]) -> list[TimeSlot]:
    """Intersection of two normalized slot lists (two-pointer sweep)."""
    a, b = normalize(a), normalize(b)
    out: list[TimeSlot] = []
    i = j = 0
    while i < len(a) and j < len(b):
        x, y = a[i], b[j]
        if x.weekday != y.weekday:
            if x.weekday < y.weekday:
                i += 1
            else:
                j += 1
            continue
        start, end = max(x.start_min, y.start_min), min(x.end_min, y.end_min)
        if start < end:
            out.append(TimeSlot(weekday=x.weekday, start_min=start, end_min=end))
        if x.end_min < y.end_min:
            i += 1
        else:
            j += 1
    return out


def common_blocks(availabilities: Sequence[Sequence[TimeSlot]], min_minutes: int) -> list[TimeSlot]:
    """Blocks of at least `min_minutes` when every participant is free."""
    if not availabilities:
        return []
    shared = reduce(intersect, availabilities[1:], normalize(availabilities[0]))
    return [s for s in shared if s.minutes >= min_minutes]


def total_minutes(slots: Iterable[TimeSlot]) -> int:
    return sum(s.minutes for s in slots)


def format_clock(minute: int) -> str:
    h, m = divmod(minute % (24 * 60), 60)
    suffix = "am" if h < 12 else "pm"
    h12 = h % 12 or 12
    return f"{h12}:{m:02d} {suffix}"


def format_slot(s: TimeSlot) -> str:
    return f"{WEEKDAY_NAMES[s.weekday]} {format_clock(s.start_min)}–{format_clock(s.end_min)}"


def format_hours(minutes: int) -> str:
    hours = round(minutes / 60, 1)
    text = f"{hours:g}"
    return f"{text} hour" if hours == 1 else f"{text} hours"
