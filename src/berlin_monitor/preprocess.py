"""Prepare raw Sentinel-2 values for analysis."""

import numpy as np

# Since processing baseline 04.00 (January 2022), L2A values carry an offset of +1000
OFFSET_BASELINE = 4.0
BOA_OFFSET = 1000
SCALE = 10000


def to_reflectance(dn, processing_baseline):
    """Convert stored Sentinel-2 L2A values (digital numbers) to surface reflectance.

    reflectance = (dn - offset) / 10000, with offset = 1000 for baseline 04.00 or newer.
    A stored value of 0 means "no data" and becomes NaN.
    """
    dn = np.asarray(dn, dtype="float64")
    offset = BOA_OFFSET if float(processing_baseline) >= OFFSET_BASELINE else 0
    reflectance = (dn - offset) / SCALE
    return np.where(dn == 0, np.nan, reflectance)
