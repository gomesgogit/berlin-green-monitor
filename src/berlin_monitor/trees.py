"""Berlin tree register: download once, keep a local copy."""
import geopandas as gpd
import pandas as pd

from berlin_monitor.config import CRS, DATA_DIR

TREES_WFS = "WFS:https://gdi.berlin.de/services/wfs/baumbestand"
TREE_LAYERS = {"street": "baumbestand:strassenbaeume", "park": "baumbestand:anlagenbaeume"}
TREES_FILE = DATA_DIR / "raw" / "trees.gpkg"


def download_trees():
    """Download street and park trees (location, height, crown) and save them."""
    parts = []
    for kind, layer in TREE_LAYERS.items():
        print("Downloading", kind, "trees ...")
        gdf = gpd.read_file(TREES_WFS, layer=layer, columns=["baumhoehe", "kronedurch"])
        gdf["kind"] = kind
        parts.append(gdf)
    trees = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True)).to_crs(CRS)
    TREES_FILE.parent.mkdir(parents=True, exist_ok=True)
    trees.to_file(TREES_FILE, driver="GPKG")
    return trees


def load_trees():
    """Return the trees from the local copy, downloading them first if needed."""
    if TREES_FILE.exists():
        return gpd.read_file(TREES_FILE)
    return download_trees()


def trees_per_district(trees, districts):
    """Tree counts, density and mean height per district.

    Trees are assigned by location (spatial join), not by the register's district name.
    A height of 0 means "not recorded" and is ignored for the median.
    """
    joined = gpd.sjoin(
        trees[["kind", "baumhoehe", "geometry"]],
        districts[["district_id", "geometry"]],
        predicate="within",
    )
    counts = joined.groupby(["district_id", "kind"]).size().unstack(fill_value=0)
    height = joined["baumhoehe"].where(joined["baumhoehe"] > 0)
    area_km2 = districts.set_index("district_id").geometry.area / 1e6

    out = pd.DataFrame({
        "n_street": counts.get("street", 0),
        "n_park": counts.get("park", 0),
        "tree_height_mean": height.groupby(joined["district_id"]).mean(),
        "area_km2": area_km2,
    }).fillna({"n_street": 0, "n_park": 0})
    out["trees_per_km2"] = (out["n_street"] + out["n_park"]) / out["area_km2"]
    out["street_trees_per_km2"] = out["n_street"] / out["area_km2"]
    return out.round(1).rename_axis("district_id").reset_index()


from berlin_monitor.config import PROJECT_ROOT

TREE_STATS_FILE = PROJECT_ROOT / "results" / "tree_stats.csv"


def save_tree_stats(districts, path=TREE_STATS_FILE):
    """Count trees per district once and save the small summary (one row per district)."""
    stats = trees_per_district(load_trees(), districts)
    path.parent.mkdir(parents=True, exist_ok=True)
    stats.to_csv(path, index=False)
    return stats


def load_tree_stats(path=TREE_STATS_FILE):
    """Read the saved per-district tree summary."""
    return pd.read_csv(path, dtype={"district_id": str})
