"""Bake compact NYC Open Data map geometry for the five pilot neighborhoods."""

import hashlib
import itertools
import json
import math
import tempfile
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYERS = {
    "streets": ("inkn-q76z", "the_geom,full_street_name,rw_type"),
    "parks": ("y6ja-fw4f", "the_geom,park_name"),
    "buildings": ("5zhs-2jue", "the_geom"),
}
catalog = json.loads((ROOT / "backend/fixtures/catalog.json").read_text())


def bake(area):
    points = [p for p in catalog if p["area"] == area]
    lat = sum(p["latitude"] for p in points) / len(points)
    lon = sum(p["longitude"] for p in points) / len(points)
    mx = 111320 * math.cos(math.radians(lat))
    reach = 1050
    w, e = lon - reach / mx, lon + reach / mx
    s, n = lat - reach / 111320, lat + reach / 111320
    box = f"POLYGON(({w} {s},{e} {s},{e} {n},{w} {n},{w} {s}))"
    atlas = {"center": [lon, lat], "mx": round(mx, 3)}
    for name, (dataset, fields) in LAYERS.items():
        query = urllib.parse.urlencode(
            {"$where": f"intersects(the_geom, '{box}')", "$select": fields, "$limit": 16000}
        )
        url = f"https://data.cityofnewyork.us/resource/{dataset}.json?{query}"
        fingerprint = hashlib.sha256(url.encode()).hexdigest()[:12]
        cache = Path(tempfile.gettempdir()) / f"scout-{dataset}-{fingerprint}.json"
        if not cache.exists():
            for attempt in range(4):
                try:
                    with urllib.request.urlopen(url, timeout=45) as response:
                        rows = json.load(response)
                    assert isinstance(rows, list) and len(rows) < 16000
                    cache.write_text(json.dumps(rows))
                    break
                except OSError:
                    if attempt == 3:
                        raise
                    time.sleep(2**attempt)
        rows = json.loads(cache.read_text())
        paths = []
        for row in rows:
            geometry = row["the_geom"]
            coords = geometry["coordinates"]
            if geometry["type"] == "MultiPolygon":
                coords = list(itertools.chain.from_iterable(coords))
            if name == "streets" and row.get("rw_type") not in {"1", "2", "3", "4", "9"}:
                continue
            for line in coords:
                projected = [
                    (round((x - lon) * mx), round((lat - y) * 111320)) for x, y, *_ in line
                ]
                if not any(abs(x) < reach and abs(y) < reach for x, y in projected):
                    continue
                cleaned = []
                for p in projected:
                    if not cleaned or abs(p[0] - cleaned[-1][0]) + abs(p[1] - cleaned[-1][1]) > 2:
                        cleaned.append(p)
                if len(cleaned) < (2 if name == "streets" else 3):
                    continue
                paths.append(
                    "M"
                    + " ".join(f"{x},{y}" for x, y in cleaned)
                    + ("Z" if name != "streets" else "")
                )
        atlas[name] = "".join(paths)
    assert all(atlas[n] for n in ("streets", "buildings"))
    return area, atlas


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        atlases = dict(pool.map(bake, sorted({p["area"] for p in catalog})))
    (ROOT / "mobile/assets/atlas.json").write_text(
        json.dumps(atlases, separators=(",", ":")) + "\n"
    )
