"""Export district results as GeoJSON for the web map."""
from berlin_monitor.boundaries import load_districts
from berlin_monitor.config import PROJECT_ROOT
from berlin_monitor.database import connect, relative_heat
from berlin_monitor.trees import load_tree_stats

WEB_DIR = PROJECT_ROOT / "docs"
SEASON = ("06-01", "08-31")   # June to August


def latest_year(con):
    """The most recent year that has NDVI data."""
    return con.execute("SELECT MAX(year(date)) FROM district_stats").fetchone()[0]


def _per_date(con, table, column, prefix, min_valid, decimals, start, end):
    """One column per date (e.g. ndvi_2025-07-01), empty where coverage was too low."""
    df = con.execute(f"""
        SELECT district_id,
               strftime(date, '%Y-%m-%d') AS d,
               CASE WHEN valid_share >= ? THEN {column} END AS v
        FROM {table}
        WHERE date BETWEEN ? AND ?
    """, [min_valid, start, end]).df()
    wide = df.pivot(index="district_id", columns="d", values="v").round(decimals)
    wide.columns = [prefix + c for c in wide.columns]
    return wide.reset_index()


def export_geojson(path=WEB_DIR / "districts.geojson", min_valid=0.8, year=None):
    """Write one polygon per district for one summer: summary, values per date, and trees."""
    con = connect()
    try:
        if year is None:
            year = latest_year(con)
        start, end = f"{year}-{SEASON[0]}", f"{year}-{SEASON[1]}"
        summer = con.execute("""
            SELECT district_id,
                   MEDIAN(ndvi_land) AS ndvi_summer,
                   MEDIAN(water_share) AS water_share,
                   COUNT(*) AS n_dates
            FROM district_stats
            WHERE valid_share >= ? AND date BETWEEN ? AND ?
            GROUP BY district_id
        """, [min_valid, start, end]).df()
        heat = relative_heat(con, min_valid, start, end)
        ndvi_dates = _per_date(con, "district_stats", "ndvi_land", "ndvi_", min_valid, 3, start, end)
        lst_dates = _per_date(con, "heat_stats", "lst_land", "lst_", min_valid, 1, start, end)
    finally:
        con.close()

    districts = load_districts()[["district_id", "district_name", "geometry"]]
    trees = load_tree_stats()[["district_id", "street_trees_per_km2", "tree_height_mean"]]

    gdf = (districts.merge(summer, on="district_id")
                    .merge(heat, on="district_id", how="left")
                    .merge(trees, on="district_id", how="left")
                    .merge(ndvi_dates, on="district_id", how="left")
                    .merge(lst_dates, on="district_id", how="left"))
    gdf[["ndvi_summer", "water_share"]] = gdf[["ndvi_summer", "water_share"]].round(3)
    gdf["lst_rel"] = gdf["lst_rel"].round(2)
    gdf["season"] = str(year)

    gdf = gdf.to_crs("EPSG:4326")
    gdf["geometry"] = gdf.geometry.simplify(0.0002)

    path.parent.mkdir(exist_ok=True)
    gdf.to_file(path, driver="GeoJSON")
    return path