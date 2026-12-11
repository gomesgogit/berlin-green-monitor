"""Store district results in a DuckDB database."""
import duckdb

from berlin_monitor.config import DATA_DIR, PROJECT_ROOT

DB_FILE = DATA_DIR / "berlin_monitor.duckdb"
RESULTS_DIR = PROJECT_ROOT / "results"
TABLES = ["district_stats", "heat_stats"]

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS district_stats (
    date DATE,
    district_id TEXT,
    district_name TEXT,
    ndvi_land DOUBLE,
    valid_share DOUBLE,
    water_share DOUBLE,
    PRIMARY KEY (date, district_id)
)
"""

CREATE_HEAT_SQL = """
CREATE TABLE IF NOT EXISTS heat_stats (
    date DATE,
    district_id TEXT,
    district_name TEXT,
    lst_land DOUBLE,
    valid_share DOUBLE,
    PRIMARY KEY (date, district_id)
)
"""


def connect(path=DB_FILE):
    """Open the database file and make sure both tables exist."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(CREATE_SQL)
    con.execute(CREATE_HEAT_SQL)
    return con


def _check_columns(df, required):
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")


REQUIRED_COLUMNS = [
    "date", "district_id", "district_name",
    "ndvi_land", "valid_share", "water_share",
]


def save_results(con, df):
    """Insert or replace NDVI results: one row per date and district."""
    _check_columns(df, REQUIRED_COLUMNS)
    con.register("new_rows", df[REQUIRED_COLUMNS])
    con.execute("""
        INSERT OR REPLACE INTO district_stats
        SELECT CAST(date AS DATE), district_id, district_name,
               ndvi_land, valid_share, water_share
        FROM new_rows
    """)
    con.unregister("new_rows")
    return len(df)


HEAT_COLUMNS = ["date", "district_id", "district_name", "lst_land", "valid_share"]


def save_heat_results(con, df):
    """Insert or replace surface temperature results: one row per date and district."""
    _check_columns(df, HEAT_COLUMNS)
    con.register("new_heat", df[HEAT_COLUMNS])
    con.execute("""
        INSERT OR REPLACE INTO heat_stats
        SELECT CAST(date AS DATE), district_id, district_name,
               lst_land, valid_share
        FROM new_heat
    """)
    con.unregister("new_heat")
    return len(df)


def monthly_medians(con, min_valid=0.8):
    """Median NDVI and water share per month and district, cloudy rows removed."""
    return con.execute("""
        SELECT strftime(date, '%Y-%m') AS month,
               district_id,
               district_name,
               MEDIAN(ndvi_land) AS ndvi_land,
               MEDIAN(water_share) AS water_share,
               COUNT(*) AS n_dates
        FROM district_stats
        WHERE valid_share >= ?
        GROUP BY month, district_id, district_name
        ORDER BY district_id, month
    """, [min_valid]).df()


def relative_heat(con, min_valid=0.8, start="1900-01-01", end="2100-12-31"):
    """Surface temperature relative to Berlin's median district, complete dates only.

    A date is complete when every district has valid_share >= min_valid.
    Only dates between start and end are used.
    Returns the mean relative temperature per district and the number of dates used.
    """
    return con.execute("""
        WITH complete AS (
            SELECT date FROM heat_stats
            WHERE date BETWEEN ? AND ?
            GROUP BY date
            HAVING COUNT(*) FILTER (WHERE valid_share >= ?)
                   = (SELECT COUNT(DISTINCT district_id) FROM heat_stats)
        ),
        rel AS (
            SELECT h.district_id,
                   h.lst_land - MEDIAN(h.lst_land) OVER (PARTITION BY h.date) AS lst_rel
            FROM heat_stats h
            JOIN complete c ON h.date = c.date
        )
        SELECT district_id, AVG(lst_rel) AS lst_rel, COUNT(*) AS n_heat_dates
        FROM rel
        GROUP BY district_id
    """, [start, end, min_valid]).df()

# Decimals to keep in the CSV files. The database keeps full precision.
# Rounding removes floating-point noise, so laptop and cloud write the same text.
ROUNDING = {
    "district_stats": "round(ndvi_land, 4) AS ndvi_land, "
                      "round(valid_share, 4) AS valid_share, "
                      "round(water_share, 4) AS water_share",
    "heat_stats": "round(lst_land, 2) AS lst_land, "
                  "round(valid_share, 4) AS valid_share",
}


def dump_results(con, folder=RESULTS_DIR):
    """Write each table to a CSV file, rounded and sorted, so Git shows only real changes."""
    folder.mkdir(parents=True, exist_ok=True)
    for table in TABLES:
        path = (folder / f"{table}.csv").as_posix()
        con.execute(
            f"COPY (SELECT * REPLACE ({ROUNDING[table]}) FROM {table} "
            f"ORDER BY date, district_id) TO '{path}' (HEADER)"
        )
    return folder

def load_results(con, folder=RESULTS_DIR):
    """Load the CSV files into the tables (insert or replace). Missing files are skipped."""
    counts = {}
    for table in TABLES:
        path = folder / f"{table}.csv"
        if not path.exists():
            continue
        con.execute(
            f"INSERT OR REPLACE INTO {table} "
            f"SELECT * FROM read_csv(?, header = true, types = {{'district_id': 'VARCHAR'}})",
            [path.as_posix()],
        )
        counts[table] = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    return counts