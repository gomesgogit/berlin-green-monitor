"""Export district results as GeoJSON for the web map."""
from berlin_monitor.boundaries import load_districts
from berlin_monitor.config import PROJECT_ROOT
from berlin_monitor.database import connect, relative_heat

WEB_DIR = PROJECT_ROOT / "docs"


def export_geojson(path=WEB_DIR / "districts.geojson", min_valid=0.8):
    """Write one polygon per district with summer NDVI and relative surface temperature."""
    con = connect()
    try:
        summer = con.execute("""
            SELECT district_id,
                   MEDIAN(ndvi_land) AS ndvi_summer,
                   MEDIAN(water_share) AS water_share,
                   COUNT(*) AS n_dates
            FROM district_stats
            WHERE valid_share >= ?
            GROUP BY district_id
        """, [min_valid]).df()
        heat = relative_heat(con, min_valid)
    finally:
        con.close()

    districts = load_districts()[["district_id", "district_name", "geometry"]]
    gdf = districts.merge(summer, on="district_id").merge(heat, on="district_id", how="left")
    gdf[["ndvi_summer", "water_share"]] = gdf[["ndvi_summer", "water_share"]].round(3)
    gdf["lst_rel"] = gdf["lst_rel"].round(2)

    gdf = gdf.to_crs("EPSG:4326")
    gdf["geometry"] = gdf.geometry.simplify(0.0002)

    path.parent.mkdir(exist_ok=True)
    gdf.to_file(path, driver="GeoJSON")
    return path
