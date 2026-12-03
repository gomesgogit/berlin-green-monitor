"""Store district results in a DuckDB database."""
import duckdb

from berlin_monitor.config import DATA_DIR

DB_FILE = DATA_DIR / "berlin_monitor.duckdb"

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


def connect(path=DB_FILE):
    """Open the database file and make sure the table exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(CREATE_SQL)
    return con


REQUIRED_COLUMNS = [
    "date", "district_id", "district_name",
    "ndvi_land", "valid_share", "water_share",
]


def save_results(con, df):
    """Insert or replace district results: one row per date and district."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    con.register("new_rows", df[REQUIRED_COLUMNS])
    con.execute("""
        INSERT OR REPLACE INTO district_stats
        SELECT CAST(date AS DATE), district_id, district_name,
               ndvi_land, valid_share, water_share
        FROM new_rows
    """)
    con.unregister("new_rows")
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
