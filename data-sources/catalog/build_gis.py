#!/usr/bin/env python3
"""List public map layers: New York State's GIS portal and some agency ArcGIS accounts.

    python3 data-sources/catalog/build_gis.py

Writes gis_ny_state.csv and gis_nyc_agency_layers.csv next to this file.
"""
import csv
import datetime
import os
import re
import time
import urllib.parse

from build_catalog import clean, get_json

STATE_HUB = "https://data.gis.ny.gov/api/search/v1/collections/dataset/items?limit=100"
ARCGIS = "https://www.arcgis.com/sharing/rest/search"
# Account names that publish city layers. Confirm the publisher before relying on a layer.
OWNERS = ["DCP_GIS", "NYCLPC", "NYCDEP", "nycem_adminpub"]
ITEM_ID = re.compile(r"[0-9a-f]{32}(_\d+)?")
COLUMNS = ["id", "name", "publisher", "type", "data_updated", "page_url", "service_url"]


def day(milliseconds):
    if not isinstance(milliseconds, (int, float)) or milliseconds <= 0:
        return ""
    return datetime.datetime.fromtimestamp(milliseconds / 1000, datetime.timezone.utc).strftime("%Y-%m-%d")


def row(item_id, name, publisher, kind, modified, page, service):
    """One row, or None if the item ID is malformed. The ID is kept exactly."""
    if not ITEM_ID.fullmatch(str(item_id or "")):
        return None
    values = [name, publisher, kind, day(modified), page, service]
    return dict(zip(COLUMNS, [item_id] + [clean(v) for v in values]))


def state_layers():
    rows, url = {}, STATE_HUB
    while url:
        data = get_json(url)
        for feature in data.get("features", []):
            p = feature.get("properties", {})
            item_id = feature.get("id") or p.get("id")
            made = row(item_id, p.get("title"), p.get("source") or p.get("owner"), p.get("type"),
                       p.get("modified"), "https://www.arcgis.com/home/item.html?id=%s" % str(item_id)[:32],
                       p.get("url"))
            if made:
                rows[made["id"]] = made
        # get_json refuses any next link that leaves the allowed https hosts.
        url = next((l.get("href") for l in data.get("links", []) if l.get("rel") == "next"), None)
        time.sleep(0.6)
    return list(rows.values())


def agency_layers():
    rows = {}
    for owner in OWNERS:
        start = 1
        while start > 0:
            query = urllib.parse.urlencode({
                "q": 'owner:%s access:public (type:"Feature Service" OR type:"Map Service")' % owner,
                "num": 100, "start": start, "f": "json"})
            data = get_json(ARCGIS + "?" + query)
            for item in data.get("results", []):
                if item.get("owner") != owner:
                    continue
                made = row(item.get("id"), item.get("title"), owner, item.get("type"), item.get("modified"),
                           "https://www.arcgis.com/home/item.html?id=%s" % item.get("id"), item.get("url"))
                if made:
                    rows[made["id"]] = made
            start = data.get("nextStart", -1)
            time.sleep(0.6)
    return list(rows.values())


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    for filename, builder in (("gis_ny_state.csv", state_layers), ("gis_nyc_agency_layers.csv", agency_layers)):
        rows = sorted(builder(), key=lambda r: (r["publisher"].lower(), r["name"].lower(), r["id"]))
        with open(os.path.join(here, filename), "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        print("%s: %d rows" % (filename, len(rows)))


if __name__ == "__main__":
    main()
