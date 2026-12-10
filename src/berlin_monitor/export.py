"""Export district results as GeoJSON for the web map."""
from berlin_monitor.boundaries import load_districts
from berlin_monitor.config import PROJECT_ROOT
from berlin_monitor.database import connect, relative_heat
from berlin_monitor.trees import load_trees, trees_per_district

WEB_DIR = PROJECT_ROOT / "docs"


def _per_date(con, table, column, prefix, min_valid, decimals):
    """One column per date (e.g. ndvi_2025-07-01), empty where coverage was too low."""
    df = con.execute(f"""
        SELECT district_id,
               strftime(date, '%Y-%m-%d') AS d,
               CASE WHEN valid_share >= ? THEN {column} END AS v
        FROM {table}
    """, [min_valid]).df()
    wide = df.pivot(index="district_id", columns="d", values="v").round(decimals)
    wide.columns = [prefix + c for c in wide.columns]
    return wide.reset_index()


def export_geojson(path=WEB_DIR / "districts.geojson", min_valid=0.8):
    """Write one polygon per district: summer summary, values per date, and trees."""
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
        ndvi_dates = _per_date(con, "district_stats", "ndvi_land", "ndvi_", min_valid, 3)
        lst_dates = _per_date(con, "heat_stats", "lst_land", "lst_", min_valid, 1)
    finally:
        con.close()

    districts = load_districts()[["district_id", "district_name", "geometry"]]
    trees = trees_per_district(load_trees(), districts)[
        ["district_id", "street_trees_per_km2", "tree_height_mean"]
    ]

    gdf = (districts.merge(summer, on="district_id")
                    .merge(heat, on="district_id", how="left")
                    .merge(trees, on="district_id", how="left")
                    .merge(ndvi_dates, on="district_id", how="left")
                    .merge(lst_dates, on="district_id", how="left"))
    gdf[["ndvi_summer", "water_share"]] = gdf[["ndvi_summer", "water_share"]].round(3)
    gdf["lst_rel"] = gdf["lst_rel"].round(2)

    gdf = gdf.to_crs("EPSG:4326")
    gdf["geometry"] = gdf.geometry.simplify(0.0002)

    path.parent.mkdir(exist_ok=True)
    gdf.to_file(path, driver="GeoJSON")
    return path
