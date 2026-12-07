"""Lead-time calculation for sanitized historical OATH snapshot records."""
from datetime import date, datetime
from statistics import median
from zoneinfo import ZoneInfo


NYC = ZoneInfo("America/New_York")


def measure_lead_time(records, *, minimum_days=7):
    """Return observed hearing lead time, never an estimate for absent rows.

    Each record needs a keyed summons hash, hearing_date and first_seen_at.
    first_seen_at is the first *recorded* snapshot, not OATH's filing time.
    """
    if not isinstance(records, list) or isinstance(minimum_days, bool) or not isinstance(minimum_days, int) or minimum_days < 0:
        raise ValueError("invalid backtest input")
    leads = []
    unknown = 0
    seen = set()
    for row in records:
        try:
            key = row["key_hash"]
            hearing = date.fromisoformat(row["hearing_date"])
            first_seen = datetime.fromisoformat(row["first_seen_at"].replace("Z", "+00:00"))
            if first_seen.tzinfo is None or not key.startswith("hmac-sha256:") or len(key) != 76:
                raise ValueError
            identity = (key, hearing)
            if identity in seen:
                continue
            seen.add(identity)
            leads.append((hearing - first_seen.astimezone(NYC).date()).days)
        except (KeyError, TypeError, ValueError, AttributeError):
            unknown += 1
    return {"n_observed": len(leads), "n_unknown": unknown,
            "median_days": median(leads) if leads else None,
            "fraction_at_least_minimum": sum(days >= minimum_days for days in leads) / len(leads) if leads else None,
            "minimum_days": minimum_days,
            "note": "First recorded snapshot is not the official filing date."}
