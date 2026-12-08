"""Scenario math for a single saved shift. Monetary estimates never enter the ranking."""

from __future__ import annotations

from datetime import date, timezone
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite

from . import adapters

DEFAULT_SCENARIO = {"average_ticket_usd": 12.0, "capture_percent": 0.5, "max_orders_per_hour": 30.0}
MAX_SCENARIO = {"average_ticket_usd": 1000, "capture_percent": 100, "max_orders_per_hour": 600}
SCENARIO_VERSION = "gross-sales-v1"


def validate_scenario(value):
    if value is None:
        return DEFAULT_SCENARIO.copy()
    if not isinstance(value, dict) or value.keys() - DEFAULT_SCENARIO.keys():
        raise ValueError("Supply ticket, capture percentage and hourly capacity as scenario inputs.")
    values = DEFAULT_SCENARIO | value
    for name, n in values.items():
        if type(n) not in (int, float) or not 0 <= n <= MAX_SCENARIO[name] or not isfinite(n):
            raise ValueError(f"{name} must be a number between 0 and {MAX_SCENARIO[name]}.")
    return values


def location_health(site, traffic):
    coverage = site["score_coverage"]
    score = site["score"]
    fields = site["field_evidence"]
    refs = []
    components = {
        "traffic": ("station_entries", "pedestrian_count"),
        "competition": ("fixed_listings", "observed_trucks"),
        "cuisine": ("sales_units_per_hour", "cuisine_listings"),
        "weather": ("precipitation_pct",),
    }
    for component, keys in components.items():
        if site["components"][component] is not None:
            refs.extend(fields[k] for k in keys if k in fields)
    if site["legal_status"] == "blocked":
        score = None
        status, label, basis = "blocked", "Blocked", site["restrictions"][0]
        refs = site["restriction_evidence_ids"]
    elif score is None or not traffic:
        score = None
        status, label, basis = (
            "insufficient_data",
            "Insufficient evidence",
            "A dated traffic signal covering the proposed service window is required for location health.",
        )
    else:
        status = "assessed" if site["ranking_status"] == "ranked" else "partial"
        label = (
            "Strong relative signals"
            if score >= 70
            else "Mixed relative signals"
            if score >= 40
            else "Lower relative signals"
        )
        basis = f"Business conditions relative to this shift's sites. Observed components cover {coverage:.0%} of the opportunity weights."
        if status == "partial":
            label = "Partial evidence"
            basis += " Evidence falls below the normal ranking threshold."
    return dict(
        score=score, coverage=coverage, status=status, label=label, basis=basis, evidence_ids=list(dict.fromkeys(refs))
    )


def traffic_signal(site, sources, start, end, mode):
    for field in ("pedestrian_count", "station_entries"):
        count = site["raw"].get(field)
        key = site["field_evidence"].get(field)
        source = sources.get(key)
        if type(count) not in (int, float) or not 0 <= count <= 1_000_000_000 or not isfinite(count) or not source:
            continue
        if mode == "fixture":
            if (
                source["kind"] != "fixture"
                or source["freshness"] != "replay"
                or not adapters.comparable_hourly_dates(source, (start, end))
            ):
                continue
        elif field == "station_entries":
            if (
                source["url"] != adapters.MTA
                or source["kind"] != "proxy"
                or source["freshness"] != "within_window"
                or not adapters.comparable_hourly_dates(source, (start, end))
            ):
                continue
        else:
            period = adapters.pedestrian_period(start, end)
            if (
                not period
                or source["kind"] != "measurement"
                or source["url"] != adapters.DOT
                or source["freshness"] != "within_window"
            ):
                continue
            try:
                month = date.fromisoformat(source["observed_at"] + "-01")
            except (TypeError, ValueError):
                continue
            if (
                not source["section"].endswith(f"sampled {period} period")
                or not 0 < (start.date() - month).days <= 370
                or start.date().replace(day=1) <= month
            ):
                continue
        return field, count, source
    return None


def sales_estimate(site, signal, scenario, start, end, mode):
    hours = Decimal(str((end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds())) / 3600
    result = dict(
        gross_usd_per_minute=None,
        estimated_orders_per_hour=None,
        status="insufficient_data",
        signal=None,
        signal_count=None,
        signal_per_hour=None,
        source_window=None,
        window_hours=float(hours),
        capacity_limited=None,
        assumptions=scenario.copy(),
        quality="Insufficient evidence",
        version=SCENARIO_VERSION,
        eligibility=site["legal_status"],
        evidence_ids=["sales-scenario"],
        reason="No dated traffic measure covers the full comparable service window.",
    )
    if site["legal_status"] == "blocked":
        result.update(
            status="blocked",
            quality="Blocked",
            reason=site["restrictions"][0],
            evidence_ids=site["restriction_evidence_ids"],
        )
        return result
    if not signal:
        return result
    field, count, source = signal
    per_hour = Decimal(str(count)) / hours
    uncapped = per_hour * Decimal(str(scenario["capture_percent"])) / 100
    capacity = Decimal(str(scenario["max_orders_per_hour"]))
    orders = min(uncapped, capacity)
    gross = orders * Decimal(str(scenario["average_ticket_usd"])) / 60

    def rounded(n):
        return float(n.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))

    station = field == "station_entries"
    label = "historical station entries" if station else "sampled pedestrian crossings"
    quality = "Historical station proxy" if station else "Sampled pedestrian traffic"
    reason = f"Assumes the chosen share of {label} becomes orders at this site. Gross sales exclude costs. Check permit and curb conditions."
    if station:
        reason += " Station entries do not measure people passing the truck."
    result.update(
        gross_usd_per_minute=rounded(gross),
        estimated_orders_per_hour=rounded(orders),
        status="modeled",
        signal=label,
        signal_count=count,
        signal_per_hour=rounded(per_hour),
        source_window=source["observed_at"],
        capacity_limited=uncapped > capacity,
        quality=("Synthetic replay · " if mode == "fixture" else "") + quality,
        reason=reason,
        evidence_ids=[source["id"], "sales-scenario"],
    )
    return result
