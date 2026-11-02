"""Tests for berlin_monitor.preprocess."""

import numpy as np
import pytest

from berlin_monitor.preprocess import to_reflectance


def test_new_baseline_subtracts_offset():
    assert to_reflectance(1285, "05.11") == pytest.approx(0.0285)


def test_old_baseline_has_no_offset():
    assert to_reflectance(1285, "03.01") == pytest.approx(0.1285)


def test_zero_is_no_data():
    assert np.isnan(to_reflectance(0, "05.11"))


from berlin_monitor.preprocess import mask_invalid


def test_mask_removes_clouds_and_keeps_vegetation():
    data = np.array([0.3, 0.3, 0.3, 0.3])
    scl = np.array([4, 9, 3, 6])   # vegetation, cloud, shadow, water
    result = mask_invalid(data, scl)
    assert result[0] == 0.3
    assert np.isnan(result[1])
    assert np.isnan(result[2])
    assert result[3] == 0.3


from berlin_monitor.preprocess import is_water


def test_is_water_finds_only_class_6():
    scl = np.array([4, 6, 5, 6])
    assert is_water(scl).tolist() == [False, True, False, True]
