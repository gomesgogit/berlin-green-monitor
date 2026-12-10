"""Process one date: from satellite scenes to one row per district."""
import numpy as np
import pandas as pd

from berlin_monitor.boundaries import load_districts
from berlin_monitor.indices import ndvi
from berlin_monitor.load import load_scenes
from berlin_monitor.preprocess import is_water, mask_invalid, to_reflectance
from berlin_monitor.zonal import zonal_mean


def _with_id_column(stats):
    """Make sure district_id is a normal column, not the index."""
    if "district_id" in stats.columns:
        return stats
    return stats.rename_axis("district_id").reset_index()


def process_date(items, date, districts=None):
    """Turn the scenes of one date into one row per district."""
    if districts is None:
        districts = load_districts()
    day_items = [it for it in items if it.datetime.date() == date]
    baseline = day_items[0].properties["s2:processing_baseline"]

    ds = load_scenes(day_items).isel(time=0)
    transform = ds.odc.geobox.affine
    scl = ds["SCL"]

    red = mask_invalid(to_reflectance(ds["B04"], baseline), scl)
    nir = mask_invalid(to_reflectance(ds["B08"], baseline), scl)
    water = np.asarray(is_water(scl))

    ndvi_land = np.where(water, np.nan, np.asarray(ndvi(red, nir), dtype=float))
    water_valid = np.asarray(mask_invalid(is_water(scl).astype(float), scl))

    land = _with_id_column(zonal_mean(ndvi_land, transform, districts))
    wat = _with_id_column(zonal_mean(water_valid, transform, districts))

    rows = land[["district_id", "mean"]].rename(columns={"mean": "ndvi_land"})
    rows = rows.merge(
        wat[["district_id", "mean", "valid_share"]].rename(columns={"mean": "water_share"}),
        on="district_id",
    )
    rows = rows.merge(districts[["district_id", "district_name"]], on="district_id")
    rows["date"] = pd.Timestamp(date)
    return rows


from berlin_monitor.load import load_landsat
from berlin_monitor.thermal import is_cloudy, is_water_landsat, to_celsius


def process_heat_date(items, date, districts=None):
    """Turn the Landsat scenes of one date into one row per district."""
    if districts is None:
        districts = load_districts()
    day_items = [it for it in items if it.datetime.date() == date]
    st = day_items[0].assets["lwir11"].extra_fields["raster:bands"][0]

    ds = load_landsat(day_items).isel(time=0)
    transform = ds.odc.geobox.affine
    qa = ds["qa_pixel"].values
    temp = to_celsius(ds["lwir11"].values, scale=st["scale"], offset=st["offset"])
    temp_land = np.where(is_cloudy(qa) | is_water_landsat(qa), np.nan, temp)

    stats = _with_id_column(zonal_mean(temp_land, transform, districts))
    rows = stats[["district_id", "mean", "valid_share"]].rename(columns={"mean": "lst_land"})
    rows = rows.merge(districts[["district_id", "district_name"]], on="district_id")
    rows["date"] = pd.Timestamp(date)
    return rows
