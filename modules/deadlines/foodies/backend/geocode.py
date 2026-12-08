"""NYC Planning address lookup for choosing a scan center."""

from .adapters import get_json

GEOCODER = "https://geosearch.planninglabs.nyc/v2/search"
BOROUGHS = {"Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"}


def search_addresses(query):
    data, _ = get_json(GEOCODER, {"text": query, "size": 8})
    if not isinstance(data, dict) or not isinstance(data.get("features"), list):
        raise ValueError("Unexpected NYC address results")

    matches = {}
    for feature in data["features"]:
        if not isinstance(feature, dict):
            continue
        geometry = feature.get("geometry")
        properties = feature.get("properties")
        if not isinstance(geometry, dict) or not isinstance(properties, dict) or geometry.get("type") != "Point":
            continue
        point = geometry.get("coordinates")
        if not isinstance(point, list) or len(point) < 2:
            continue
        lon, lat = point[:2]
        if type(lat) not in (int, float) or type(lon) not in (int, float):
            continue
        if not (40.49 <= lat <= 40.92 and -74.26 <= lon <= -73.70):
            continue
        borough = properties.get("borough")
        label = properties.get("label")
        if not isinstance(borough, str) or borough not in BOROUGHS or not isinstance(label, str) or not label.strip():
            continue
        matches.setdefault((lat, lon), {"label": label.strip()[:160], "latitude": lat, "longitude": lon, "borough": borough})
    return list(matches.values())[:5]
