"""Run the whole pipeline for a date range: search, process, save."""
import argparse

from berlin_monitor.boundaries import load_districts
from berlin_monitor.database import connect, save_heat_results, save_results
from berlin_monitor.process import process_date, process_heat_date
from berlin_monitor.search import coverage_by_date, search_landsat, search_scenes


def run(start, end):
    """Sentinel-2 NDVI: process every clear date between start and end and save it."""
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


def run_heat(start, end, min_coverage=0.3):
    """Landsat surface temperature: process dates that cover enough of Berlin."""
    items = search_landsat(start, end)
    coverage = coverage_by_date(items)
    dates = [d for d, c in coverage.items() if c >= min_coverage]
    skipped = [str(d) for d, c in coverage.items() if c < min_coverage]
    print(f"Landsat: {len(items)} scenes, {len(coverage)} dates, {len(dates)} used")
    print("Skipped, too little coverage:", skipped)
    districts = load_districts()
    con = connect()
    try:
        for d in dates:
            rows = process_heat_date(items, d, districts)
            n = save_heat_results(con, rows)
            print(d, f"coverage {coverage[d]:.2f},", n, "rows saved")
    finally:
        con.close()
    return len(dates)


def main():
    parser = argparse.ArgumentParser(description="Berlin green monitor pipeline")
    parser.add_argument("--start", required=True, help="first date, YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="last date, YYYY-MM-DD")
    parser.add_argument("--layer", choices=["ndvi", "heat", "all"], default="all",
                        help="which layer to update (default: all)")
    args = parser.parse_args()
    if args.layer in ("ndvi", "all"):
        run(args.start, args.end)
    if args.layer in ("heat", "all"):
        run_heat(args.start, args.end)


if __name__ == "__main__":
    main()
