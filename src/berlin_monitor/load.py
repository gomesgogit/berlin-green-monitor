"""Load satellite bands from STAC items into an xarray Dataset."""

import odc.stac

from berlin_monitor.config import BERLIN_BBOX, CRS, RESOLUTION

# Red, near infrared and the scene classification layer (clouds, water, shadows ...)
S2_BANDS = ["B04", "B08", "SCL"]


def load_scenes(items, bands=S2_BANDS, bbox=BERLIN_BBOX, crs=CRS, resolution=RESOLUTION):
    """Load the given bands for Berlin, one mosaic per day.

    Tiles from the same day are merged (groupby="solar_day").
    Continuous bands are resampled bilinearly, the SCL class layer with nearest neighbour.
    """
    return odc.stac.load(
        items,
        bands=bands,
        bbox=bbox,
        crs=crs,
        resolution=resolution,
        groupby="solar_day",
        resampling={"*": "bilinear", "SCL": "nearest"},
    )


import odc.stac

from berlin_monitor.config import BERLIN_BBOX, CRS

LANDSAT_BANDS = ["lwir11", "qa_pixel"]


def load_landsat(items, bbox=BERLIN_BBOX, crs=CRS, resolution=30):
    """Load Landsat surface temperature and quality layer, one mosaic per day.

    qa_pixel holds bit flags, so it must use nearest neighbour, never averaging.
    """
    return odc.stac.load(
        items, bands=LANDSAT_BANDS, bbox=bbox, crs=crs, resolution=resolution,
        groupby="solar_day",
        resampling={"lwir11": "bilinear", "qa_pixel": "nearest"},
    )
