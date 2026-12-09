import numpy as np
import pytest

from berlin_monitor.thermal import is_cloudy, is_water_landsat, to_celsius


def test_to_celsius_known_value():
    # 44000 * 0.00341802 + 149 - 273.15 = 26.24288
    assert to_celsius(44000) == pytest.approx(26.24288, abs=1e-4)


def test_to_celsius_nodata_is_nan():
    assert np.isnan(to_celsius(0))


def test_clear_land():
    assert not is_cloudy(21824)
    assert not is_water_landsat(21824)


def test_clear_water():
    assert not is_cloudy(21952)
    assert is_water_landsat(21952)


def test_cloud_and_shadow_bits():
    assert is_cloudy(1 << 3)
    assert is_cloudy(1 << 4)
