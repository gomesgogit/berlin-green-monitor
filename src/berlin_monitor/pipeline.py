"""Run the whole pipeline for a date range: search, process, save."""
import argparse
from datetime import date, timedelta

from berlin_monitor.boundaries import load_districts
from berlin_monitor.database import (connect, dump_results, load_results,
                                     save_heat_results, save_results)
from berlin_monitor.process import process_date, process_heat_date
from berlin_monitor.search import coverage_by_date, search_landsat, search_scenes


def run(start, end):
    """Sentinel-2 NDVI: process every clear date between start and end and save it."""
    items = search_scenes(start, end)
    dates = sorted({it.datetime.date() for it in items})
    print(f"Sentinel-2: {len(items)} scenes, {len(dates)} dates between {start} and {end}")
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


def date_range(args):
    """Use --start/--end if given, otherwise the last --days days up to today."""
    if args.start and args.end:
        return args.start, args.end
    if args.days:
        today = date.today()
        return (today - timedelta(days=args.days)).isoformat(), today.isoformat()
    raise SystemExit("Give either --start and --end, or --days.")


def main():
    parser = argparse.ArgumentParser(description="Berlin green monitor pipeline")
    parser.add_argument("--start", help="first date, YYYY-MM-DD")
    parser.add_argument("--end", help="last date, YYYY-MM-DD")
    parser.add_argument("--days", type=int, help="instead of --start/--end: the last N days")
    parser.add_argument("--layer", choices=["ndvi", "heat", "all"], default="all",
                        help="which layer to update (default: all)")
    parser.add_argument("--export", action="store_true",
                        help="update the web map data at the end")
    args = parser.parse_args()
    start, end = date_range(args)

    con = connect()
    try:
        print("Loaded from CSV:", load_results(con))
    finally:
        con.close()

    if args.layer in ("ndvi", "all"):
        run(start, end)
    if args.layer in ("heat", "all"):
        run_heat(start, end)

    con = connect()
    try:
        dump_results(con)
    finally:
        con.close()
    print("Results written to CSV")

    if args.export:
        from berlin_monitor.export import export_geojson
        print("Map data written:", export_geojson())


if __name__ == "__main__":
    import os
    import sys
    import traceback

    code = 0
    try:
        main()
    except SystemExit as e:
        if isinstance(e.code, str):
            print(e.code, file=sys.stderr)
            code = 1
        else:
            code = e.code or 0
    except Exception:
        traceback.print_exc()
        code = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)