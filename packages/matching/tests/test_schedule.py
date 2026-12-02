import pytest
from conftest import slot
from pydantic import ValidationError

from studysync_matching.schedule import (
    common_blocks,
    format_hours,
    format_slot,
    intersect,
    normalize,
    total_minutes,
)


def test_normalize_merges_overlapping_and_touching_slots():
    merged = normalize([slot(0, 10, 11), slot(0, 9, 10), slot(0, 10.5, 12), slot(2, 9, 10)])
    assert merged == [slot(0, 9, 12), slot(2, 9, 10)]


def test_intersect_handles_partial_and_multiple_overlaps():
    a = [slot(1, 9, 12), slot(1, 14, 18)]
    b = [slot(1, 11, 15), slot(1, 17, 20)]
    assert intersect(a, b) == [slot(1, 11, 12), slot(1, 14, 15), slot(1, 17, 18)]


def test_intersect_different_days_is_empty():
    assert intersect([slot(0, 9, 12)], [slot(1, 9, 12)]) == []


def test_intersect_is_symmetric():
    a = [slot(0, 8, 10), slot(3, 13, 17), slot(3, 18, 21)]
    b = [slot(3, 9, 14), slot(3, 16, 19), slot(0, 9, 9.5)]
    assert intersect(a, b) == intersect(b, a)


def test_common_blocks_drops_short_overlaps():
    a = [slot(2, 9, 11), slot(4, 13, 13.75)]
    b = [slot(2, 10, 12), slot(4, 12, 14)]
    blocks = common_blocks([a, b], min_minutes=60)
    assert blocks == [slot(2, 10, 11)]  # the 45-minute Friday overlap is not useful


def test_common_blocks_three_people():
    blocks = common_blocks([[slot(0, 9, 13)], [slot(0, 10, 14)], [slot(0, 8, 12)]], 60)
    assert blocks == [slot(0, 10, 12)]
    assert total_minutes(blocks) == 120


def test_slot_validation():
    with pytest.raises(ValidationError):
        slot(0, 12, 11)
    with pytest.raises(ValidationError):
        slot(7, 9, 10)


def test_formatting():
    assert format_slot(slot(1, 15, 17.5)) == "Tue 3:00 pm–5:30 pm"
    assert format_slot(slot(6, 0, 0.5)) == "Sun 12:00 am–12:30 am"
    assert format_hours(270) == "4.5 hours"
    assert format_hours(60) == "1 hour"
