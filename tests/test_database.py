import pandas as pd
import pytest

from berlin_monitor.database import connect, save_results


@pytest.fixture
def con(tmp_path):
    con = connect(tmp_path / "test.duckdb")
    yield con
    con.close()


def make_rows(ndvi_mitte):
    return pd.DataFrame({
        "date": ["2025-07-01", "2025-07-01"],
        "district_id": ["01", "02"],
        "district_name": ["Mitte", "Pankow"],
        "ndvi_land": [ndvi_mitte, 0.6],
        "valid_share": [1.0, 0.9],
        "water_share": [0.05, 0.02],
    })


def test_save_writes_rows(con):
    save_results(con, make_rows(0.4))
    n = con.sql("SELECT COUNT(*) FROM district_stats").fetchone()[0]
    assert n == 2


def test_saving_twice_replaces(con):
    save_results(con, make_rows(0.4))
    save_results(con, make_rows(0.5))
    rows = con.sql(
        "SELECT ndvi_land FROM district_stats WHERE district_id = '01'"
    ).fetchall()
    assert rows == [(0.5,)]


def test_missing_column_raises(con):
    with pytest.raises(ValueError):
        save_results(con, make_rows(0.4).drop(columns="water_share"))


def test_monthly_medians_skips_cloudy_rows(con):
    from berlin_monitor.database import monthly_medians
    clear = make_rows(0.4)
    cloudy = make_rows(0.9)
    cloudy["date"] = "2025-07-15"
    cloudy["valid_share"] = [0.5, 0.9]
    save_results(con, clear)
    save_results(con, cloudy)
    result = monthly_medians(con)
    mitte = result[result["district_id"] == "01"].iloc[0]
    assert mitte["n_dates"] == 1
    assert mitte["ndvi_land"] == pytest.approx(0.4)


def test_save_heat_writes_and_replaces(con):
    from berlin_monitor.database import save_heat_results
    rows = pd.DataFrame({
        "date": ["2025-07-02", "2025-07-02"],
        "district_id": ["01", "02"],
        "district_name": ["Mitte", "Pankow"],
        "lst_land": [44.2, 43.6],
        "valid_share": [0.98, 1.0],
    })
    save_heat_results(con, rows)
    rows["lst_land"] = [45.0, 43.6]
    save_heat_results(con, rows)
    result = con.sql(
        "SELECT district_id, lst_land FROM heat_stats ORDER BY district_id"
    ).fetchall()
    assert result == [("01", 45.0), ("02", 43.6)]


def test_relative_heat_uses_complete_dates_only(con):
    from berlin_monitor.database import relative_heat, save_heat_results
    complete = pd.DataFrame({
        "date": ["2025-07-02", "2025-07-02"],
        "district_id": ["01", "02"],
        "district_name": ["Mitte", "Pankow"],
        "lst_land": [44.0, 42.0],
        "valid_share": [1.0, 1.0],
    })
    cloudy = complete.assign(date="2025-07-19", lst_land=[50.0, 30.0], valid_share=[0.5, 1.0])
    save_heat_results(con, complete)
    save_heat_results(con, cloudy)
    result = relative_heat(con).set_index("district_id")
    assert result.loc["01", "lst_rel"] == pytest.approx(1.0)
    assert result.loc["02", "lst_rel"] == pytest.approx(-1.0)
    assert result.loc["01", "n_heat_dates"] == 1


def test_dump_and_load_round_trip(con, tmp_path):
    from berlin_monitor.database import connect, dump_results, load_results
    save_results(con, make_rows(0.4))
    dump_results(con, tmp_path)

    fresh = connect(tmp_path / "fresh.duckdb")
    counts = load_results(fresh, tmp_path)
    ids = [r[0] for r in fresh.sql("SELECT district_id FROM district_stats ORDER BY district_id").fetchall()]
    fresh.close()

    assert counts["district_stats"] == 2
    assert ids == ["01", "02"]


def test_relative_heat_respects_date_range(con):
    from berlin_monitor.database import relative_heat, save_heat_results
    day_2025 = pd.DataFrame({
        "date": ["2025-07-02", "2025-07-02"],
        "district_id": ["01", "02"],
        "district_name": ["Mitte", "Pankow"],
        "lst_land": [44.0, 42.0],
        "valid_share": [1.0, 1.0],
    })
    day_2024 = day_2025.assign(date="2024-07-02", lst_land=[30.0, 40.0])
    save_heat_results(con, day_2025)
    save_heat_results(con, day_2024)
    result = relative_heat(con, start="2025-06-01", end="2025-08-31").set_index("district_id")
    assert result.loc["01", "lst_rel"] == pytest.approx(1.0)
    assert result.loc["01", "n_heat_dates"] == 1
