"""Turn a typed address into shared place IDs using NYC Planning GeoSearch.

GeoSearch returns its best guess, so this module accepts a result only when the house
number matches what was typed and every such result points to one tax lot.
"""
import json
from urllib.parse import urlencode

from . import snapshots

GEOSEARCH = "https://geosearch.planninglabs.nyc/v2/search"


def _unsure(reason):
    return {"matched": False, "reason": reason}


def resolve_address(address, fetcher=snapshots.fetch):
    words = address.strip().split()
    if not words or not any(c.isdigit() for c in words[0]):
        return _unsure("Start the address with a house number")
    house = words[0].rstrip(",").upper()
    url = GEOSEARCH + "?" + urlencode({"text": address, "size": 10})
    features = json.loads(fetcher(url)).get("features") or []

    matches = []
    for feature in features:
        props = feature.get("properties") or {}
        pad = (props.get("addendum") or {}).get("pad") or {}
        if str(props.get("housenumber", "")).upper() == house and pad.get("bbl"):
            matches.append((feature, props, pad))
    if not matches:
        return _unsure("No address with that house number was found")
    if len({pad["bbl"] for _, _, pad in matches}) > 1:
        return _unsure("More than one lot matches; add the borough or ZIP code")

    feature, props, pad = matches[0]
    bin_ = pad.get("bin")
    if bin_ and bin_.endswith("000000"):  # placeholder used when the building is unknown
        bin_ = None
    lon, lat = feature["geometry"]["coordinates"]
    return {
        "matched": True,
        "label": props.get("label"),
        "bbl": pad["bbl"],
        "bin": bin_,
        "lat": lat,
        "lon": lon,
    }
