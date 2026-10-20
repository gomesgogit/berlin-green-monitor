"""Project settings: area of interest, data sources, filters and paths."""

from pathlib import Path

# Project folders (this file is in src/berlin_monitor/, so the project root is two levels up)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

# Bounding box around Berlin in WGS84 (longitude/latitude):
# (min longitude, min latitude, max longitude, max latitude)
BERLIN_BBOX = (13.08, 52.33, 13.77, 52.68)

# Microsoft Planetary Computer STAC catalogue (free, no account needed for searching)
STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"

# Sentinel-2 surface reflectance (Level-2A, atmospherically corrected)
S2_COLLECTION = "sentinel-2-l2a"

# Maximum cloud cover of a scene in percent
MAX_CLOUD_COVER = 20

# Output grid: ETRS89 / UTM zone 33N, the official coordinate system for Berlin's open data
CRS = "EPSG:25833"

# Pixel size in metres (20 m keeps downloads small while we develop; Sentinel-2 red and NIR are 10 m)
RESOLUTION = 20

# Berlin district boundaries (ALKIS, Geoportal Berlin, licence dl-de/zero-2.0)
DISTRICTS_WFS = "https://gdi.berlin.de/services/wfs/alkis_bezirke"
DISTRICTS_LAYER = "alkis_bezirke:bezirksgrenzen"
