"""Opt-in collection of privacy-minimized official OATH fixtures.

Run from the repository root:
    python modules/deadlines/collect_oath.py

This is a stratified convenience sample, not a random sample or a labelled
replay evaluation. No raw response, ticket number, or pseudonymization key is
written. Ticket aliases are stable only within one collection.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets
from tempfile import NamedTemporaryFile
from time import sleep
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

try:
    from .verify_summons import parse_sane_date
except ImportError:
    from verify_summons import parse_sane_date

DATASET = "jz4z-kudi"
HOST = "https://data.cityofnewyork.us"
API = f"{HOST}/resource/{DATASET}.json"
CATALOG = f"{HOST}/api/views/{DATASET}.json"
OUTPUT = Path(__file__).parent / "fixtures" / "oath_official_sample.json"
FIELDS = ("ticket_number", "hearing_date", "hearing_status", "hearing_result")
STRATA = {
    "issued_or_rescheduled": "hearing_status IN ('NEW ISSUANCE', 'RESCHEDULED')",
    "defaulted": "hearing_status = 'DEFAULTED'",
    "completed": "hearing_status = 'HEARING COMPLETED'",
    "missing_status": "hearing_status IS NULL",
}
PAGE_SIZE = 85
MIN_ROWS = 200
# Reviewed publisher codes. Preserve exact variants, and count unfamiliar
# categories without persisting arbitrary strings that could contain PII.
KNOWN_STATUS = frozenset({
    "PAID IN FULL", "WRITTEN OFF", "HEARING COMPLETED", "DOCKETED", "DEFAULTED",
    "NEW ISSUANCE", "RESCHEDULED", "APPEAL DECIS RENDERD", "PAY BEFORE ISS",
    "ASSIGNED", "STAYED", "STIPULATION OFFERED", "HRG BEFORE ASSIGN",
    "ACCEPTED FOR APPEAL", "ASSIGNED TO APPEALS", "PERFECTION REQUIRED",
    "STIP NEEDS REVIEW", "STAY DENIED", "STAY REQUESTED", "ADJOURNED",
})
KNOWN_RESULT = frozenset({
    "IN VIOLATION", "WRITTEN OFF", "DEFAULTED", "DISMISSED", "DEFAULT",
    "SETTL IN-VIO", "SUSTAINED", "Sustained", "STIPULATED", "DEFAULT/NO APPEARNCE",
    "Default/ No Appearance", "POP IN-VIOL", "Dismissed Defective Service",
    "Dismissed No Violation/On the Merits", "ADMIT IN-VIO", "ADJOURNED",
    "REOPENED/DEFAULT/CON", "POP/IN-VIOL", "Dismissed - Wrong Party Named", "NONE",
})
CODES = {"hearing_status": KNOWN_STATUS, "hearing_result": KNOWN_RESULT}
TRANSIENT = {408, 429, 500, 502, 503, 504}


def _fetch_json(url):
    for attempt in range(2):
        try:
            request = Request(url, headers={"Accept": "application/json", "User-Agent": "nyc-module-kit"})
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as problem:
            retry_after = problem.headers.get("Retry-After")
            if attempt or problem.code not in TRANSIENT or (
                retry_after is not None and (not retry_after.isdecimal() or int(retry_after) > 5)
            ):
                raise ValueError(f"NYC Open Data returned HTTP {problem.code}.") from None
            sleep(int(retry_after) if retry_after is not None else 2)
        except OSError:
            if attempt:
                raise ValueError("NYC Open Data was unreachable or timed out.") from None
            sleep(2)
        except (UnicodeError, json.JSONDecodeError):
            raise ValueError("NYC Open Data did not return valid JSON.") from None


def _source_time(metadata, fetched_at):
    stamp = metadata.get("rowsUpdatedAt") if isinstance(metadata, dict) else None
    if type(stamp) is not int:
        raise ValueError("NYC Open Data did not provide a valid rowsUpdatedAt timestamp.")
    try:
        updated_at = datetime.fromtimestamp(stamp, timezone.utc)
    except (ValueError, OSError, OverflowError):
        raise ValueError("NYC Open Data returned an invalid snapshot timestamp.") from None
    if updated_at.year < 2000 or updated_at > fetched_at:
        raise ValueError("NYC Open Data returned a snapshot timestamp outside the usable range.")
    return updated_at


def _iso(instant):
    return instant.isoformat().replace("+00:00", "Z")


def _sanitize(pages, as_of, secret):
    rows = {}
    conflicts = set()
    quality = Counter()
    for page in pages:
        for raw in page:
            ticket = raw.get("ticket_number") if isinstance(raw, dict) else None
            if not isinstance(ticket, str) or not re.fullmatch(r"[0-9]{9}[0-9A-Za-z]", ticket.strip()):
                quality["invalid_ticket_rows_skipped"] += 1
                continue
            alias = hmac.new(secret, ticket.strip().encode("ascii"), hashlib.sha256).hexdigest()
            raw_date = raw.get("hearing_date")
            day = parse_sane_date(raw_date, today=as_of.date())
            if day is None:
                quality["missing_hearing_date" if raw_date in (None, "") else "invalid_hearing_date"] += 1
            row = {"ticket_number": alias, "hearing_date": day.isoformat() if day is not None else None}
            for field, allowed in CODES.items():
                value = raw.get(field)
                if value in (None, ""):
                    row[field] = None
                elif isinstance(value, str) and value in allowed:
                    row[field] = value
                else:
                    quality[f"unreviewed_{field}_values_omitted"] += 1
                    row[field] = "UNKNOWN"
            if alias in rows:
                if row != rows[alias]:
                    conflicts.add(alias)
                else:
                    quality["equivalent_duplicate_rows"] += 1
            else:
                rows[alias] = row
    quality["conflicting_tickets_excluded"] = len(conflicts)
    return [row for alias, row in sorted(rows.items()) if alias not in conflicts], dict(quality)


def _inventory(metadata, rows):
    columns = {column["fieldName"]: column for column in metadata.get("columns", [])}
    inventory = {}
    for field, allowed in CODES.items():
        profile = columns.get(field, {}).get("cachedContents", {})
        cardinality = profile.get("cardinality")
        reviewed_top = sorted(
            entry["item"] for entry in profile.get("top", [])
            if isinstance(entry.get("item"), str) and entry["item"] in allowed
        )
        inventory[field] = {
            "sample_value_counts": dict(sorted(Counter(row[field] for row in rows if row[field] in allowed).items())),
            "sample_missing_or_omitted": sum(row[field] not in allowed for row in rows),
            "catalog_distinct_non_null_count": int(cardinality) if isinstance(cardinality, str) and cardinality.isdecimal() else None,
            "catalog_reviewed_top_values": reviewed_top,
        }
    return inventory


def collect(fetch=_fetch_json):
    metadata = fetch(CATALOG)
    started_at = datetime.now(timezone.utc)
    as_of = _source_time(metadata, started_at)
    pages = []
    queries = []
    for stratum, where in STRATA.items():
        params = {"$select": ",".join(FIELDS), "$where": where, "$limit": PAGE_SIZE}
        page = fetch(f"{API}?{urlencode(params)}")
        if not isinstance(page, list) or len(page) > PAGE_SIZE:
            raise ValueError("NYC Open Data returned an unexpected row response.")
        pages.append(page)
        queries.append({"stratum": stratum, "where": where, "limit": PAGE_SIZE, "received": len(page)})
    retrieved_at = datetime.now(timezone.utc)
    confirmed_metadata = fetch(CATALOG)
    if _source_time(confirmed_metadata, datetime.now(timezone.utc)) != as_of:
        raise ValueError("The publisher updated OATH during collection; retry for a single snapshot.")
    rows, quality = _sanitize(pages, as_of, secrets.token_bytes(32))
    if len(rows) < MIN_ROWS:
        raise ValueError(f"Collected only {len(rows)} usable rows; at least {MIN_ROWS} are required.")
    return {
        "origin": "official_nyc_open_data",
        "note": "Sanitized real observations. Ticket values are per-snapshot aliases. This sample has no evaluation labels.",
        "dataset_id": DATASET,
        "api_url": API,
        "metadata_url": CATALOG,
        "as_of": _iso(as_of),
        "fetch_started_at": _iso(started_at),
        "fetched_at": _iso(retrieved_at),
        "selected_fields": list(FIELDS),
        "queries": queries,
        "quality": quality,
        "inventory": _inventory(metadata, rows),
        "oath_rows": rows,
    }


def _write_fixture(path, snapshot):
    temporary_path = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as writer:
            temporary_path = Path(writer.name)
            json.dump(snapshot, writer, indent=2)
            writer.write("\n")
        temporary_path.replace(path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory-only", action="store_true", help="Print the reviewed publisher catalog profile.")
    args = parser.parse_args()
    try:
        if args.inventory_only:
            metadata = _fetch_json(CATALOG)
            as_of = _source_time(metadata, datetime.now(timezone.utc))
            print(json.dumps({
                "dataset_id": DATASET,
                "as_of": _iso(as_of),
                "metadata_url": CATALOG,
                "fields": _inventory(metadata, []),
            }, indent=2))
            return
        snapshot = collect()
        _write_fixture(OUTPUT, snapshot)
    except (OSError, ValueError) as problem:
        parser.exit(1, f"OATH collection failed: {problem}\n")
    print(f"Saved {len(snapshot['oath_rows'])} sanitized OATH rows, publisher as of {snapshot['as_of']}.")


if __name__ == "__main__":
    main()
