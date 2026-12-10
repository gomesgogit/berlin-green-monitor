"""Search the STAC catalogue for satellite scenes."""

import planetary_computer
import pystac_client

from berlin_monitor.config import BERLIN_BBOX, MAX_CLOUD_COVER, S2_COLLECTION, STAC_URL


def open_catalog():
    """Connect to the Planetary Computer STAC catalogue."""
    return pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)


def search_scenes(start, end, max_cloud=MAX_CLOUD_COVER, bbox=BERLIN_BBOX):
    """Find Sentinel-2 L2A scenes between two dates, sorted by date.

    start, end: dates as text, for example "2025-06-01"
    max_cloud: maximum cloud cover in percent
    bbox: (min lon, min lat, max lon, max lat)
    """
    catalog = open_catalog()
    search = catalog.search(
        collections=[S2_COLLECTION],
        bbox=bbox,
        datetime=f"{start}/{end}",
        query={"eo:cloud_cover": {"lt": max_cloud}},
    )
    items = search.item_collection()
    return sorted(items, key=lambda item: item.datetime)


from collections import defaultdict

from shapely.geometry import box, shape
from shapely.ops import unary_union

from berlin_monitor.config import BERLIN_BBOX, MAX_CLOUD_COVER

LANDSAT_COLLECTION = "landsat-c2-l2"


def search_landsat(start, end, max_cloud=MAX_CLOUD_COVER, bbox=BERLIN_BBOX):
    """Search Landsat 8 and 9 Level-2 scenes over the area, sorted by time."""
    search = open_catalog().search(
        collections=[LANDSAT_COLLECTION], bbox=bbox, datetime=f"{start}/{end}",
        query={"eo:cloud_cover": {"lt": max_cloud},
               "platform": {"in": ["landsat-8", "landsat-9"]}},
    )
    return sorted(search.items(), key=lambda it: it.datetime)


def coverage_by_date(items, bbox=BERLIN_BBOX):
    """Share of the area covered by the scene footprints of each date (0 to 1)."""
    area = box(*bbox)
    by_date = defaultdict(list)
    for it in items:
        by_date[it.datetime.date()].append(shape(it.geometry))
    return {d: unary_union(g).intersection(area).area / area.area
            for d, g in sorted(by_date.items())}
