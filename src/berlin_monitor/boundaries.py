"""Administrative boundaries for Berlin."""

import geopandas as gpd

from berlin_monitor.config import CRS, DATA_DIR, DISTRICTS_LAYER, DISTRICTS_WFS

DISTRICTS_FILE = DATA_DIR / "raw" / "districts.gpkg"


def download_districts():
    """Download the 12 Berlin districts from the WFS and keep ID, name and geometry."""
    districts = gpd.read_file(f"WFS:{DISTRICTS_WFS}", layer=DISTRICTS_LAYER, encoding="utf-8")
    districts = districts[["gem", "namgem", "geometry"]].rename(
        columns={"gem": "district_id", "namgem": "district_name"}
    )
    return districts.to_crs(CRS)


def load_districts():
    """Return the districts, from the local copy if it exists, otherwise download and save them."""
    if DISTRICTS_FILE.exists():
        return gpd.read_file(DISTRICTS_FILE)
    districts = download_districts()
    DISTRICTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    districts.to_file(DISTRICTS_FILE, driver="GPKG")
    return districts
