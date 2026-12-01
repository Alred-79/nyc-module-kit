#!/usr/bin/env python3
"""Rebuild the catalog CSVs from the public Socrata catalog API.

Standard library only. Run:  python3 build_catalog.py
Writes nyc_open_data.csv and ny_state_open_data.csv next to this file.
"""
import csv
import datetime
import json
import os
import time
import urllib.parse
import urllib.request

PORTALS = [
    ("data.cityofnewyork.us", "nyc_open_data.csv"),
    ("data.ny.gov", "ny_state_open_data.csv"),
]
API = "https://api.us.socrata.com/api/catalog/v1"
PAGE = 500
# Types that answer row queries at /resource/<id>.json
ROW_TYPES = {"dataset", "filter"}
COLUMNS = ["id", "name", "category", "agency", "type", "provenance",
           "data_updated", "page_url", "api_url"]
USER_AGENT = "open-data-catalog-client/1.0"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.load(resp)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))


def clean(value):
    text = " ".join(str(value or "").split())
    # Stop spreadsheet programs from treating a cell as a formula.
    return "'" + text if text[:1] in ("=", "+", "@") else text


def to_row(domain, item):
    res = item["resource"]
    cls = item.get("classification", {})
    meta = {m.get("key"): m.get("value") for m in cls.get("domain_metadata", [])}
    agency = next((v for k, v in meta.items()
                   if k and k.lower().endswith("_agency")), None)
    uid = res["id"]
    api_url = ""
    if res.get("type") in ROW_TYPES:
        api_url = "https://%s/resource/%s.json" % (domain, uid)
    return {
        "id": uid,
        "name": clean(res.get("name")),
        "category": clean(cls.get("domain_category")),
        "agency": clean(agency or res.get("attribution")),
        "type": res.get("type", ""),
        "provenance": res.get("provenance") or "",
        "data_updated": (res.get("data_updated_at") or "")[:10],
        "page_url": item.get("permalink") or item.get("link") or "",
        "api_url": api_url,
    }


def fetch_portal(domain):
    rows, offset, total = {}, 0, None
    while total is None or offset < total:
        query = urllib.parse.urlencode({
            "domains": domain, "search_context": domain,
            "limit": PAGE, "offset": offset, "order": "createdAt ASC"})
        data = get_json(API + "?" + query)
        total = data["resultSetSize"]
        if not data["results"]:
            break
        for item in data["results"]:
            row = to_row(domain, item)
            rows[row["id"]] = row
        offset += PAGE
        time.sleep(0.6)
    return sorted(rows.values(), key=lambda r: (r["name"].lower(), r["id"])), total


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    for domain, filename in PORTALS:
        rows, total = fetch_portal(domain)
        with open(os.path.join(here, filename), "w", newline="",
                  encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        print("%s: %d rows written, API reported %d, pulled %s" % (
            domain, len(rows), total, datetime.date.today().isoformat()))


if __name__ == "__main__":
    main()
