# Berlin Green Monitor
**Live map:** https://gomesgogit.github.io/berlin-green-monitor/

## Why

Berlin is one of the green cities in Europe. But how is dealing with new hot and long dry summer periods? Are the parks enough to keep a cooling effect?. Trees and green areas in general are under stress in the city and higher pressure in long dry summer periods. This project makes it easier to see how green each district is, how that changes over a summer, and how reliable each value is, using only free and open data. It is built as a pipeline rather than a one-off analysis, so new dates can be added with one command. This is an indicator that can be used as one of many tools to answer the questions above.

## What it is

A small, reproducible pipeline that measures how green each of Berlin's 12 districts is, using free Sentinel-2 satellite data. One command searches the satellite archive, removes clouds, computes vegetation (NDVI) per district and stores the results in a database.

![NDVI per district, summer 2025](outputs/ndvi_time_series_2025.png)

## What it does

1. **Search** Sentinel-2 L2A scenes over Berlin in a date range (STAC, Microsoft Planetary Computer), keeping scenes with at most 20 % cloud cover.
2. **Load** red, near-infrared and the scene classification layer at 20 m, one mosaic per day (EPSG:25833).
3. **Clean** the data: convert to surface reflectance (including the offset for processing baseline 04.00+), mask clouds, shadows and missing data.
4. **Compute** NDVI on land only (water is measured separately as a water share).
5. **Summarise** per district with zonal statistics, including `valid_share`: how much of the district was actually visible.
6. **Store** one row per date and district in DuckDB. Saving is idempotent: running the same day twice replaces the rows instead of duplicating them.

## Results, summer 2025

- 36 scenes gave **9 clear dates** (June 3, July 1, August 5).
- Districts that were less than 80 % visible on a date (clouds over the city) are excluded: 11 of 108 values.
- Greenest districts: **Treptow-Köpenick** and **Steglitz-Zehlendorf** (NDVI about 0.67). Least green: **Friedrichshain-Kreuzberg** and **Mitte** (about 0.41 to 0.44).
- July values looks lower than June and August in most districts, but it is based on a single date, so this is not a reliable seasonal trend.

## Quick start

```bash
conda env create -f environment.yml
conda activate berlin-monitor
pip install -e .
pytest
python -m berlin_monitor.pipeline --start 2025-06-01 --end 2025-08-31
```

The database is written to `data/berlin_monitor.duckdb`. Notebooks in `notebooks/` show the first NDVI map and the time series chart.

## Project structure

```
src/berlin_monitor/
    config.py       settings (area, CRS, resolution, data paths)
    search.py       STAC search
    load.py         loading bands as a daily mosaic
    preprocess.py   reflectance, cloud and water masks
    indices.py      NDVI
    boundaries.py   district boundaries (Berlin WFS, cached)
    zonal.py        zonal statistics per polygon
    process.py      one date to one row per district
    database.py     DuckDB storage and monthly medians
    pipeline.py     command line entry point
tests/              17 tests (pytest)
notebooks/          exploration and charts
```

## Limitations

- 20 m pixels miss narrow canals and small green spaces.
- Few clear dates per summer; months are not equally reliable.
- The 20 % cloud filter works per satellite tile, so clouds over the city can remain. `valid_share` catches these per district.

## Data

- Sentinel-2 L2A: contains modified Copernicus Sentinel data 2025, accessed via Microsoft Planetary Computer.
- District boundaries: ALKIS Bezirke, Geoportal Berlin (gdi.berlin.de).

## Next steps

Automatic updates with GitHub Actions, a web map of the districts, and a land surface temperature layer from Landsat.

Built with AI assistance (Claude). Design decisions, testing and validation by the author.