"""Tests for berlin_monitor.zonal."""

import geopandas as gpd
import numpy as np
import pytest
from rasterio.transform import from_origin
from shapely.geometry import box

from berlin_monitor.zonal import zonal_mean


def test_zonal_mean_two_zones():
    # 2 x 4 pixel grid of 1 m, top-left corner at (0, 2)
    values = np.array([[0.8, 0.6, 0.2, 0.1],
                       [0.7, np.nan, 0.3, 0.2]])
    transform = from_origin(0, 2, 1, 1)
    zones = gpd.GeoDataFrame(
        {"district_id": ["A", "B"]},
        geometry=[box(0, 0, 2, 2), box(2, 0, 4, 2)],   # left half, right half
    )
    result = zonal_mean(values, transform, zones).set_index("district_id")

    assert result.loc["A", "mean"] == pytest.approx(0.7)
    assert result.loc["A", "valid_pixels"] == 3
    assert result.loc["A", "valid_share"] == pytest.approx(0.75)
    assert result.loc["B", "valid_share"] == pytest.approx(1.0)
