from datetime import datetime

import pytest
from shapely.geometry import box, mapping

from berlin_monitor.search import coverage_by_date

AREA = (0, 0, 10, 10)


class FakeItem:
    def __init__(self, day, footprint):
        self.datetime = datetime(2025, 7, day)
        self.geometry = mapping(footprint)


def test_two_halves_cover_everything():
    items = [FakeItem(1, box(0, 0, 5, 10)), FakeItem(1, box(5, 0, 10, 10))]
    assert coverage_by_date(items, AREA)[datetime(2025, 7, 1).date()] == pytest.approx(1.0)


def test_corner_only():
    items = [FakeItem(2, box(0, 0, 5, 5))]
    assert coverage_by_date(items, AREA)[datetime(2025, 7, 2).date()] == pytest.approx(0.25)


def test_overlap_counts_once():
    items = [FakeItem(3, box(0, 0, 6, 10)), FakeItem(3, box(4, 0, 10, 10))]
    assert coverage_by_date(items, AREA)[datetime(2025, 7, 3).date()] == pytest.approx(1.0)
