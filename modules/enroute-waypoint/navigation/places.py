"""Google Places API (New) Text Search, along a walking route.

Google data is shown live inside this module only; we store nothing but place IDs, and it
never goes into shared cards or reports (plan/SHARED.md, data rules).
"""
from .http import Http
from .routing import api_key

SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
SOURCE = "google-places"
FIELDS = ",".join(f"places.{f}" for f in (
    "id", "displayName", "location", "rating", "userRatingCount", "primaryType",
    "businessStatus", "currentOpeningHours.openNow", "formattedAddress",
))
PAGE_SIZE = 20


def search_request(text_query, encoded_polyline=None, center=None, radius_m=500, page_size=PAGE_SIZE):
    body = {"textQuery": text_query, "pageSize": page_size}
    if encoded_polyline:
        body["searchAlongRouteParameters"] = {"polyline": {"encodedPolyline": encoded_polyline}}
    elif center:
        body["locationBias"] = {"circle": {"center": {"latitude": center[0], "longitude": center[1]},
                                           "radius": float(radius_m)}}
    return body


def parse_places(response):
    """Normalise results; drops places Google marks as closed and anything without a location."""
    out = []
    for p in (response or {}).get("places") or []:
        loc = p.get("location") or {}
        if p.get("businessStatus") not in (None, "OPERATIONAL") or "latitude" not in loc or not p.get("id"):
            continue
        out.append({
            "place_id": p["id"],
            "name": (p.get("displayName") or {}).get("text") or "",
            "lat": loc["latitude"], "lng": loc["longitude"],
            "rating": p.get("rating"),
            "user_rating_count": p.get("userRatingCount"),
            "open_now": (p.get("currentOpeningHours") or {}).get("openNow"),
            "primary_type": p.get("primaryType"),
            "address": p.get("formattedAddress"),
            "source": SOURCE,
        })
    return out


def search(text_query, encoded_polyline=None, center=None, radius_m=500, http=None, key=None):
    """Up to 20 places matching text_query, along the route if a polyline is given."""
    headers = {"X-Goog-Api-Key": key or api_key(), "X-Goog-FieldMask": FIELDS}
    body = search_request(text_query, encoded_polyline, center, radius_m)
    return parse_places((http or Http()).post_json(SEARCH_URL, body, headers))
