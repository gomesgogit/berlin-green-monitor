"""Landsat surface temperature: conversion to Celsius and cloud mask."""
import numpy as np

LANDSAT_BAD_BITS = (0, 1, 3, 4)   # fill, dilated cloud, cloud, cloud shadow
LANDSAT_WATER_BIT = 7


def to_celsius(dn, scale=0.00341802, offset=149.0):
    """Convert stored Landsat surface temperature values to degrees Celsius.

    kelvin = dn * scale + offset, celsius = kelvin - 273.15.
    A stored value of 0 means "no data" and becomes NaN.
    """
    dn = np.asarray(dn, dtype=float)
    celsius = dn * scale + offset - 273.15
    return np.where(dn == 0, np.nan, celsius)


def _bit(qa, bit):
    """Read one yes/no flag (0 or 1) from the qa_pixel number."""
    return (np.asarray(qa).astype(np.int64) >> bit) & 1


def is_cloudy(qa):
    """True where qa_pixel flags fill, dilated cloud, cloud or cloud shadow."""
    return sum(_bit(qa, b) for b in LANDSAT_BAD_BITS) > 0


def is_water_landsat(qa):
    """True where qa_pixel flags water."""
    return _bit(qa, LANDSAT_WATER_BIT) == 1
