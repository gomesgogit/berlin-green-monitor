"""Run the whole pipeline for a date range: search, process, save."""
import argparse

from berlin_monitor.boundaries import load_districts
from berlin_monitor.database import connect, save_results
from berlin_monitor.process import process_date
from berlin_monitor.search import search_scenes


def run(start, end):
    """Process every clear date between start and end and save it."""
    items = search_scenes(start, end)
    dates = sorted({it.datetime.date() for it in items})
    print(f"{len(items)} scenes, {len(dates)} dates between {start} and {end}")
    districts = load_districts()
    con = connect()
    try:
        for d in dates:
            rows = process_date(items, d, districts)
            n = save_results(con, rows)
            print(d, n, "rows saved")
    finally:
        con.close()
    return len(dates)


def main():
    parser = argparse.ArgumentParser(description="Berlin green monitor pipeline")
    parser.add_argument("--start", required=True, help="first date, YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="last date, YYYY-MM-DD")
    args = parser.parse_args()
    run(args.start, args.end)


if __name__ == "__main__":
    main()
