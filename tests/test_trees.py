import geopandas as gpd
from shapely.geometry import Point, box

from berlin_monitor.trees import trees_per_district


def test_trees_per_district_counts_and_height():
    districts = gpd.GeoDataFrame(
        {"district_id": ["01", "02"]},
        geometry=[box(0, 0, 1000, 1000), box(1000, 0, 2000, 1000)],
        crs="EPSG:25833",
    )
    trees = gpd.GeoDataFrame(
        {"kind": ["street", "street", "park", "street"],
         "baumhoehe": [10.0, 20.0, 0.0, 5.0]},
        geometry=[Point(100, 100), Point(200, 200), Point(300, 300), Point(1500, 500)],
        crs="EPSG:25833",
    )
    out = trees_per_district(trees, districts).set_index("district_id")
    assert out.loc["01", "n_street"] == 2
    assert out.loc["01", "n_park"] == 1
    assert out.loc["01", "tree_height_mean"] == 15.0
    assert out.loc["01", "trees_per_km2"] == 3.0
    assert out.loc["02", "n_park"] == 0


def test_load_tree_stats_keeps_leading_zeros(tmp_path):
    from berlin_monitor.trees import load_tree_stats
    path = tmp_path / "tree_stats.csv"
    path.write_text("district_id,street_trees_per_km2\n009,256.4\n")
    df = load_tree_stats(path)
    assert df.loc[0, "district_id"] == "009"
