"""Current route-level MTA service notices for routes serving a shift's candidate stations."""

from datetime import datetime, timezone
from http.client import HTTPException

from . import adapters

SOURCE_URL = "https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/camsys%2Fsubway-alerts.json"
MAX_ALERTS = 3


def _active(periods, now):
    # GTFS alerts without a period apply while they appear in the feed.
    if periods == []:
        return True
    if not isinstance(periods, list):
        return False
    for period in periods:
        if not isinstance(period, dict):
            continue
        start, end = period.get("start", 0), period.get("end", float("inf"))
        if type(start) is int and (type(end) is int or "end" not in period) and start <= now < end:
            return True
    return False


def current_alerts(candidates):
    routes = {site["id"]: set(site.get("routes") or []) for site in candidates}
    matches = {site: [] for site in routes}
    snapshot = {
        "status": "unavailable", "source": "MTA subway service alerts", "source_url": SOURCE_URL,
        "observed_at": None, "retrieved_at": None, "by_candidate": matches,
    }
    if not any(routes.values()):
        return snapshot
    try:
        feed, snapshot["retrieved_at"] = adapters.get_json(SOURCE_URL, cache_seconds=45)
        now = datetime.now(timezone.utc).timestamp()
        stamp = feed["header"]["timestamp"]
        if type(stamp) is not int or feed["header"].get("incrementality", "FULL_DATASET") != "FULL_DATASET":
            return snapshot
        snapshot["observed_at"] = datetime.fromtimestamp(stamp, timezone.utc).isoformat()
        if not -30 <= now - stamp <= 300 or not isinstance(feed["entity"], list):
            return snapshot
        for entity in feed["entity"]:
            alert = entity.get("alert") if isinstance(entity, dict) and not entity.get("is_deleted") else None
            if not isinstance(alert, dict) or not _active(alert.get("active_period", []), now):
                continue
            translations = alert.get("header_text", {}).get("translation", [])
            text = next((t["text"] for t in translations if isinstance(t, dict)
                         and t.get("language") == "en" and isinstance(t.get("text"), str)), "")
            text = " ".join(text.split())
            if not text:
                continue
            if len(text) > 400:
                text = text[:399].rstrip() + "…"
            # A stop- or trip-specific selector could refer to a different station along the route.
            affected = {s["route_id"] for s in alert.get("informed_entity", []) if isinstance(s, dict)
                        and s.get("agency_id", "MTASBWY") == "MTASBWY" and isinstance(s.get("route_id"), str)
                        and not s.get("stop_id") and not s.get("trip")}
            for site, served in routes.items():
                if len(matches[site]) >= MAX_ALERTS or not (overlap := served & affected):
                    continue
                item = {"text": text, "routes": sorted(overlap)}
                if item not in matches[site]:
                    matches[site].append(item)
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        snapshot["by_candidate"] = {site: [] for site in routes}
        return snapshot
    snapshot["status"] = "current"
    return snapshot
