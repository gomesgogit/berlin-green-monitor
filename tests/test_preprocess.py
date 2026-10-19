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
