#!/usr/bin/env python3
"""Rebuild the catalog CSVs from the public Socrata catalog API.

Standard library only. Run:  python3 build_catalog.py
Writes one CSV per portal next to this file.
"""
import csv
import datetime
import json
import os
import re
import time
import urllib.parse
import urllib.request

PORTALS = [
    ("data.cityofnewyork.us", "nyc_open_data.csv"),
    ("data.ny.gov", "ny_state_open_data.csv"),
    ("health.data.ny.gov", "ny_state_health_data.csv"),
    ("data.nj.gov", "new_jersey_open_data.csv"),
    ("data.transportation.gov", "us_transportation_data.csv"),
    ("data.cdc.gov", "us_cdc_health_data.csv"),
]
API = "https://api.us.socrata.com/api/catalog/v1"
PAGE = 500
# Types that answer row queries at /resource/<id>.json
ROW_TYPES = {"dataset", "filter"}
COLUMNS = ["id", "name", "category", "agency", "type", "provenance",
           "data_updated", "page_url", "api_url", "description"]
USER_AGENT = "open-data-catalog-client/1.0"
ID_SHAPE = re.compile(r"[a-z0-9]{4}-[a-z0-9]{4}")
# The only places the catalog scripts may fetch from, including after redirects.
ALLOWED_HOSTS = {"api.us.socrata.com", "data.gis.ny.gov", "www.arcgis.com"}
FORMULA_STARTS = ("=", "+", "-", "@", "＝", "＋", "－", "＠")


def check_url(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in ALLOWED_HOSTS:
        raise ValueError("catalog requests go only to the listed https hosts")


class _CheckedRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(_CheckedRedirects)


def get_json(url):
    check_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(4):
        try:
            with OPENER.open(req, timeout=60) as resp:
                return json.load(resp)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))


def clean(value):
    """One line of printable text that a spreadsheet will not run as a formula."""
    text = "".join(c if c.isprintable() else " " for c in str(value or ""))
    text = " ".join(text.split())
    # Spreadsheets can treat these first characters (and full-width forms) as a formula.
    return "'" + text if text.startswith(FORMULA_STARTS) else text


def to_row(domain, item):
    """One catalog row, or None if the item has no well-formed dataset ID."""
    res = item["resource"]
    uid = str(res.get("id") or "")
    if not ID_SHAPE.fullmatch(uid):
        return None
    cls = item.get("classification", {})
    meta = {m.get("key"): m.get("value") for m in cls.get("domain_metadata", [])}
    agency = next((v for k, v in meta.items()
                   if k and k.lower().endswith("_agency")), None)
    api_url = ""
    if res.get("type") in ROW_TYPES:
        api_url = "https://%s/resource/%s.json" % (domain, uid)
    row = {
        "name": res.get("name"),
        "category": cls.get("domain_category"),
        "agency": agency or res.get("attribution"),
        "type": res.get("type"),
        "provenance": res.get("provenance"),
        "data_updated": (res.get("data_updated_at") or "")[:10],
        "page_url": item.get("permalink") or item.get("link"),
        "api_url": api_url,
        "description": " ".join(str(res.get("description") or "").split())[:300],
    }
    # Every other field comes from the portal, so each is cleaned. The ID is checked
    # above and kept exactly, so cleaning can never merge two records.
    return {"id": uid, **{key: clean(value) for key, value in row.items()}}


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
            if row is None:
                print("%s: skipped an item with a malformed ID" % domain)
                continue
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
