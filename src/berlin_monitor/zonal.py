"""Statistics of raster values within polygons (zonal statistics)."""

import numpy as np
import pandas as pd
from rasterio.features import rasterize


def zonal_mean(values, transform, zones, id_column="district_id"):
    """Mean of a 2D array within each polygon.

    values: 2D array (for example NDVI), NaN where masked
    transform: affine transform of the array (where the grid lies on the map)
    zones: GeoDataFrame with polygons in the same CRS as the array
    Returns a table with mean, number of valid pixels, total pixels and valid share per zone.
    """
    values = np.asarray(values)
    zone_grid = rasterize(
        ((geom, number) for number, geom in enumerate(zones.geometry, start=1)),
        out_shape=values.shape,
        transform=transform,
        fill=0,
        dtype="int32",
    )
    table = pd.DataFrame({"zone": zone_grid.ravel(), "value": values.ravel()})
    table = table[table["zone"] > 0]
    stats = table.groupby("zone")["value"].agg(mean="mean", valid_pixels="count", total_pixels="size")
    stats["valid_share"] = stats["valid_pixels"] / stats["total_pixels"]
    stats.index = zones[id_column].to_numpy()[stats.index - 1]
    stats.index.name = id_column
    return stats.reset_index()
