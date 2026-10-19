"""Tests for berlin_monitor.config."""

from berlin_monitor.config import BERLIN_BBOX, MAX_CLOUD_COVER


def test_bbox_min_is_smaller_than_max():
    min_lon, min_lat, max_lon, max_lat = BERLIN_BBOX
    assert min_lon < max_lon
    assert min_lat < max_lat


def test_bbox_is_around_berlin():
    min_lon, min_lat, max_lon, max_lat = BERLIN_BBOX
    # The Brandenburg Gate (13.377, 52.516) must lie inside the box
    assert min_lon < 13.377 < max_lon
    assert min_lat < 52.516 < max_lat


def test_cloud_cover_is_a_percentage():
    assert 0 <= MAX_CLOUD_COVER <= 100
