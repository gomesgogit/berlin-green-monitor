# Berlin Green Monitor
**Live map:** https://gomesgogit.github.io/berlin-green-monitor/

## Why

Berlin is one of the greenest cities in Europe. But how is it dealing with new, hot and long dry summer periods? Are the parks enough to keep a cooling effect? Trees and green areas in general are under stress in the city and under higher pressure in long dry summer periods. This project makes it easier to see how green each district is, how hot it gets compared with the rest of the city, how that changes over a summer, and how reliable each value is, using only free and open data. It is built as a pipeline rather than a one-off analysis, and it updates itself every week in summer. This is an indicator that can be used as one of many tools to answer the questions above.

## What it is

A small, reproducible pipeline that measures how green and how hot each of Berlin's 12 districts is, using free Sentinel-2 and Landsat satellite data. One command searches the satellite archives, removes clouds, computes vegetation (NDVI) and land surface temperature per district and stores the results in a database. A web map shows the results in 2D and 3D, with a time slider over all clear dates.

![Relative surface temperature per district with 3D buildings](outputs/heat_3D.png)

![NDVI per district, summer 2025](outputs/ndvi_time_series_2025.png)

## What it does

1. **Search** Sentinel-2 L2A scenes (at most 20 % cloud cover) and Landsat Collection 2 Level-2 scenes over Berlin in a date range (STAC, Microsoft Planetary Computer). For Landsat, dates whose footprints cover less than 30 % of Berlin are skipped.
2. **Load** red, near-infrared and the scene classification layer at 20 m, and the Landsat thermal band (`lwir11`) and quality band (`qa_pixel`) at 30 m, one mosaic per day (EPSG:25833).
3. **Clean** the data: convert to surface reflectance (including the offset for processing baseline 04.00+) and to °C (scale and offset read from the STAC metadata), mask clouds, shadows, water and missing data.
4. **Compute** NDVI on land only (water is measured separately as a water share) and land surface temperature on land only.
5. **Summarise** per district with zonal statistics, including `valid_share`: how much of the district was actually visible.
6. **Store** one row per date and district in DuckDB (`district_stats`, `heat_stats`). Saving is idempotent: running the same day twice replaces the rows instead of duplicating them.
7. **Export** the summer summary, the values per date and the street tree statistics to `docs/districts.geojson` for the web map.

## The web map

- **Green**, **Heat** and **3D** buttons. 3D shows the buildings on top of the heat layer.
- A **time slider** over all clear dates, starting with the summer summary.
- A popup per district with NDVI, relative temperature, water share and street trees.
- Built with MapLibre GL JS and OpenFreeMap, published with GitHub Pages from the `docs/` folder.

## Results, summer 2025

- 36 Sentinel-2 scenes gave **9 clear dates** (June 3, July 1, August 5).
- Districts that were less than 80 % visible on a date (clouds over the city) are excluded: 11 of 108 values.
- Greenest districts: **Treptow-Köpenick** and **Steglitz-Zehlendorf** (NDVI about 0.67). Least green: **Friedrichshain-Kreuzberg** and **Mitte** (about 0.41 to 0.44).
- July values look lower than June and August in most districts, but they are based on a single date, so this is not a reliable seasonal trend.
- Landsat: 9 dates found, 7 used (2 covered only 4 % of Berlin). Only **2 July** and **19 August** had all 12 districts clear.
- Surface temperatures from different days can't be compared directly, because the weather dominates (Berlin median 43.9 °C on 2 July, 30 to 33 °C in August). The map therefore shows **relative temperature**: each district minus the median district on the same day, using the two complete days only.
- **Greener districts are cooler.** The forested districts were up to 3.6 °C cooler than the median district, the dense centre up to 1.3 °C warmer. Across the 12 districts, summer NDVI and relative temperature correlate at −0.91. The district ranking was very similar on both days (Spearman 0.895).
- Exception: **Tempelhof-Schöneberg**, where the open, dry Tempelhofer Feld heats up despite being green.

## Street trees

Street and park trees come from the Berlin tree register (Baumbestand, Geoportal Berlin WFS): about 435,000 street trees and 528,000 park trees. Forests are not included. Crown diameter is almost never recorded, and tree height is often missing or rounded, so the map shows the number of street trees per km² and the mean height.

Street trees per km² correlate **positively** with heat (+0.56). This does not mean trees make districts warmer: dense districts have more streets, so more street trees, and also more heat. Urban density is a confounder. Testing whether street trees cool would need a block-level comparison of similar areas.

## Automation

A GitHub Actions workflow (`.github/workflows/update.yml`) runs every Monday from May to September, and can also be started by hand for any date range. It installs the environment, runs the tests, processes the last 30 days, rebuilds the map data and commits only if the data really changed.

The database itself is not in Git. The results are stored as sorted CSV files in `results/`, so every update shows up as a readable change in the Git history. Values are rounded before saving (NDVI to 4 decimals, temperature to 2), because different machines compute the last digits differently, and that noise should not look like new data.

## Quick start

```bash
conda env create -f environment.yml
conda activate berlin-monitor
pip install -e .
pytest
python -m berlin_monitor.pipeline --start 2025-06-01 --end 2025-08-31 --layer all --export
python -m http.server 8000 --directory docs
```

The database is written to `data/berlin_monitor.duckdb`, and the map runs at `http://localhost:8000`. Notebooks in `notebooks/` show the first NDVI map, the time series chart and the heat analysis.

## Project structure

```
src/berlin_monitor/
    config.py       settings (area, CRS, resolution, data paths)
    search.py       STAC search and Landsat coverage check
    load.py         loading bands as a daily mosaic
    preprocess.py   reflectance, cloud and water masks
    indices.py      NDVI
    thermal.py      Landsat temperature and quality flags
    boundaries.py   district boundaries (Berlin WFS, cached)
    trees.py        street and park trees per district (Berlin WFS)
    zonal.py        zonal statistics per polygon
    process.py      one date to one row per district
    database.py     DuckDB storage, relative temperature, CSV dump and load
    export.py       GeoJSON for the web map
    pipeline.py     command line entry point
tests/              31 tests (pytest)
notebooks/          exploration and charts
results/            results as CSV (tracked in Git)
docs/               web map (GitHub Pages)
.github/workflows/  weekly update
```

## Limitations

- 20 m (Sentinel-2) and 30 m (Landsat) pixels miss narrow canals, small green spaces and single streets.
- Few clear dates per summer; months are not equally reliable.
- The cloud filter works per satellite scene, so clouds over the city can remain. `valid_share` catches these per district (on 11 August, Landsat covered all of Berlin but only 10 districts were clear).
- Land surface temperature is the temperature of the surface (roofs, roads, grass), not the air temperature people feel.
- Districts are large and mixed areas. With 12 districts, correlations show a pattern, not a proof.
- The street tree register does not include forests and has many missing heights.

## Data

- Sentinel-2 L2A: contains modified Copernicus Sentinel data 2025, accessed via Microsoft Planetary Computer.
- Landsat Collection 2 Level-2: Landsat data courtesy of the U.S. Geological Survey, accessed via Microsoft Planetary Computer.
- District boundaries: ALKIS Bezirke, Geoportal Berlin (gdi.berlin.de).
- Street and park trees: Baumbestand Berlin, Geoportal Berlin (gdi.berlin.de).
- Basemap: OpenFreeMap, © OpenStreetMap contributors.

## Next steps

Street trees per km of street (OpenStreetMap) instead of per km², a block-level comparison of similar areas, and shade from LiDAR.

Built with AI assistance (Claude). Design decisions, testing and validation by the author.