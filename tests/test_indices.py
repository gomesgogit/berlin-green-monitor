"""Tests for berlin_monitor.indices."""

import numpy as np
import pytest

from berlin_monitor.indices import ndvi


def test_ndvi_vegetation_is_high():
    assert ndvi(0.05, 0.40) == pytest.approx(0.7778, abs=1e-4)


def test_ndvi_equal_bands_is_zero():
    assert ndvi(0.2, 0.2) == 0.0


def test_ndvi_zero_denominator_is_nan():
    assert np.isnan(ndvi(0, 0))


def test_ndvi_works_on_arrays():
    red = np.array([[0.05, 0.2], [0.0, 0.1]])
    nir = np.array([[0.40, 0.2], [0.0, 0.3]])
    result = ndvi(red, nir)
    assert result.shape == (2, 2)
    assert np.isnan(result[1, 0])
