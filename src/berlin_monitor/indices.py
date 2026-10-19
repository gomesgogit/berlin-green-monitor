"""Spectral indices calculated from satellite bands."""

import numpy as np


def ndvi(red, nir):
    """Normalized Difference Vegetation Index.

    NDVI = (NIR - Red) / (NIR + Red)

    Values range from -1 to 1: dense vegetation is high (about 0.6 to 0.9),
    bare soil and buildings are low (about 0 to 0.2), water is negative.
    Where NIR + Red is 0, the result is NaN instead of an error.
    """
    red = np.asarray(red, dtype="float64")
    nir = np.asarray(nir, dtype="float64")
    denominator = nir + red
    with np.errstate(divide="ignore", invalid="ignore"):
        result = (nir - red) / denominator
    return np.where(denominator == 0, np.nan, result)
