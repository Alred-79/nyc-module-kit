"""Verify a summons against saved OATH rows without network or model calls."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import re
from typing import Any

CHECK_ID = "deadlines.summons@0.1.0"
MAX_SNAPSHOT_AGE = timedelta(hours=48)
OATH_FIELDS = frozenset({
    "ticket_number",
    "hearing_date",
    "violation_location_borough",
    "violation_location_block_no",
    "violation_location_lot_no",
})
BOROUGH_CODES = {
    "MANHATTAN": "1",
    "BRONX": "2",
    "BROOKLYN": "3",
    "QUEENS": "4",
    "STATEN IS": "5",
    "STATEN ISLAND": "5",
}
DATE_PATTERN = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
TIME_PATTERN = r"T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?"
HEARING_DATE_PATTERN = re.compile(rf"{DATE_PATTERN}(?:{TIME_PATTERN})?")
INSTANT_PATTERN = re.compile(rf"{DATE_PATTERN}{TIME_PATTERN}(?:Z|[+-][0-9]{{2}}:[0-5][0-9])")
MASKABLE_TICKET_PATTERN = re.compile(r"[0-9]{9}[0-9A-Za-z]")
PROTECTED_TICKET_PATTERN = re.compile(r"[0-9a-f]{64}")
MAX_OATH_SNAPSHOT_ROWS = 50_000
PRIVATE_OPERATIONAL = "private_operational"
OPERATIONAL_TICKET_SCHEME = "oath-operational-hmac-sha256-v1"
PUBLIC_TICKET_SCHEME = "oath-snapshot-alias-v1"
PROTECTED_SCHEMES = (OPERATIONAL_TICKET_SCHEME, PUBLIC_TICKET_SCHEME)


def strip_names(row: dict[str, Any]) -> dict[str, Any]:
    """Keep only the OATH fields needed to verify a hearing date."""
    return {key: value for key, value in row.items() if key in OATH_FIELDS}


def parse_sane_date(value: str | None, *, today: date | None = None) -> date | None:
    """Accept an ISO date or OATH floating timestamp within the project bounds."""
    if not isinstance(value, str) or not HEARING_DATE_PATTERN.fullmatch(value):
        return None
    try:
        parsed = datetime.fromisoformat(value).date()
    except ValueError:
        return None

    ref = today or date.today()
    latest_day = (ref.year + 3, ref.month, ref.day)
    if parsed.year < 2000 or (parsed.year, parsed.month, parsed.day) > latest_day:
        return None
    return parsed


def derive_bbl(row: dict[str, Any]) -> str | None:
    """Build an NYC tax-lot key from the violation location when all parts are usable."""
    borough = row.get("violation_location_borough")
    block = row.get("violation_location_block_no")
    lot = row.get("violation_location_lot_no")
    if not all(isinstance(part, str) for part in (borough, block, lot)):
        return None

    code = BOROUGH_CODES.get(borough.strip().upper())
    block, lot = block.strip(), lot.strip()
    if code is None or not re.fullmatch(r"[0-9]{1,5}", block) or not re.fullmatch(r"[0-9]{1,4}", lot):
        return None
    if int(block) == 0 or int(lot) == 0:
        return None
    return code + block.zfill(5) + lot.zfill(4)


def _parse_instant(value: Any) -> datetime | None:
    if not isinstance(value, str) or not INSTANT_PATTERN.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def _ticket_number(value: Any) -> str:
    if not isinstance(value, str) or len(value) > 80:
        return ""
    ticket = value.strip()
    return ticket if MASKABLE_TICKET_PATTERN.fullmatch(ticket) or PROTECTED_TICKET_PATTERN.fullmatch(ticket) else ""


def _lookup_ticket(value: Any) -> str:
    # The OATH form illustrates 4-3-3 ASCII space grouping. Do not strip
    # arbitrary punctuation or change the protected identifier format.
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4} [0-9]{3} [0-9]{2}[0-9A-Za-z]", value.strip()):
        value = value.strip().replace(" ", "")
    ticket = _ticket_number(value)
    return ticket.upper() if MASKABLE_TICKET_PATTERN.fullmatch(ticket) else ticket


def verify_summons(report: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    """Compare a report against one OATH snapshot (jz4z-kudi).

    Pass a timezone-bearing ISO timestamp in inputs["now"] for deterministic
    replay. inputs["as_of"] is the snapshot time and is required for a decision.
    Matching requires comparable ticket text in the report and snapshot. The
    caller owns consent and any resolution of stored keyed hashes before matching.
    """
    report = report if isinstance(report, dict) else {}
    inputs = inputs if isinstance(inputs, dict) else {"now": None}
    now = _parse_instant(inputs["now"]) if "now" in inputs else datetime.now(timezone.utc)
    ran_at = (now or datetime.now(timezone.utc)).isoformat().replace("+00:00", "Z")
    report_id = report.get("report_id")
    if not isinstance(report_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", report_id):
        report_id = "unknown"
    verification = {
        "verification_id": f"ver_{report_id}",
        "report_id": report_id,
        "check_id": CHECK_ID,
        "sources": [],
        "result": "unverifiable",
        "official_status": "silent",
        "ran_at": ran_at,
    }
    if now is None:
        return {**verification, "explanation": "The verification clock is invalid."}

    as_of = _parse_instant(inputs.get("as_of"))
    if as_of is None or as_of > now:
        return {**verification, "explanation": "The OATH snapshot time is missing, invalid, or in the future."}

    subject = report.get("subject_key")
    if subject is not None and (not isinstance(subject, dict) or subject.get("type") not in ("summons_number", "bbl")):
        return {**verification, "explanation": "The report has an unsupported subject key."}
    subject = subject if isinstance(subject, dict) else {}
    claim = report.get("claim")
    claim = claim if isinstance(claim, dict) else {}
    raw_claim_number = claim.get("summons_number")
    claim_number = _lookup_ticket(raw_claim_number)
    if raw_claim_number is not None and not claim_number:
        return {**verification, "explanation": "The claimed summons number is invalid."}

    if subject.get("type") == "summons_number":
        subject_number = _lookup_ticket(subject.get("value"))
        if not subject_number or (claim_number and subject_number != claim_number):
            return {
                **verification,
                "explanation": "The summons number in the subject is missing or conflicts with the claim.",
            }
        claim_number = subject_number

    if not claim_number:
        return {**verification, "explanation": "An exact summons number is required. A BBL alone cannot identify a summons."}

    raw_rows = inputs.get("oath_rows")
    if not isinstance(raw_rows, (list, tuple)):
        raw_rows = ()
    if len(raw_rows) > MAX_OATH_SNAPSHOT_ROWS:
        return {**verification, "explanation": "The snapshot exceeds the offline verification limit."}
    rows = (strip_names(row) for row in raw_rows if isinstance(row, dict))
    matches = []
    source_spellings = set()
    shapes = set()
    protected = bool(PROTECTED_TICKET_PATTERN.fullmatch(claim_number))
    for row in rows:
        raw_ticket = row.get("ticket_number")
        candidate = _lookup_ticket(raw_ticket)
        if candidate:
            shapes.add(bool(PROTECTED_TICKET_PATTERN.fullmatch(candidate)))
        if candidate == claim_number:
            matches.append(row)
            source_spellings.add(raw_ticket.strip())
    scheme = inputs.get("identifier_scheme")
    declared = report.get("identifier_scheme")
    if (scheme is not None and (scheme not in PROTECTED_SCHEMES or not protected or shapes - {True})
        or declared is not None and (declared not in PROTECTED_SCHEMES or not protected or declared != scheme)
        or shapes and shapes != {protected}):
        return {**verification, "explanation": "The summons identifier scheme does not match the OATH snapshot."}
    if len(source_spellings) > 1:
        return {**verification, "explanation": "A summons normalization collision requires review."}
    if matches:
        verification["sources"] = [{
            "name": "OATH Hearings Division Case Status",
            "dataset_id": "jz4z-kudi",
            "row_ref": (f"****{claim_number[-4:]}" if MASKABLE_TICKET_PATTERN.fullmatch(claim_number)
                        else f"alias:{claim_number[:12]}"),
            "as_of": inputs["as_of"],
        }]

    if now - as_of > MAX_SNAPSHOT_AGE:
        return {
            **verification,
            "explanation": "The OATH snapshot is stale (older than 48 hours). The hearing may have changed.",
        }
    if not matches:
        return {
            **verification,
            "explanation": "No exact summons number matched in the OATH snapshot. New summonses can take days to appear.",
        }

    # Duplicate rows can agree on the normalized day even when their date formats differ.
    official_dates = {parse_sane_date(row.get("hearing_date"), today=now.date()) for row in matches}
    locations = {derive_bbl(row) for row in matches}
    official_bbls = locations - {None}
    if len(official_dates) > 1 or len(official_bbls) > 1:
        return {**verification, "explanation": "OATH rows for the same summons conflict on hearing date or BBL."}
    if subject.get("type") == "bbl":
        subject_bbl = subject.get("value")
        if (
            not isinstance(subject_bbl, str)
            or not re.fullmatch(r"[1-5][0-9]{9}", subject_bbl)
            or subject_bbl[1:6] == "00000"
            or subject_bbl[6:] == "0000"
        ):
            return {**verification, "explanation": "The report's BBL is invalid."}
        if official_bbls and subject_bbl not in official_bbls:
            return {**verification, "explanation": "The exact OATH summons match has a different BBL from the report."}
        if None in locations:
            return {**verification, "explanation": "The hearing-date evidence cannot establish the reported BBL."}

    official_date = next(iter(official_dates))
    claimed_date = parse_sane_date(claim.get("hearing_date"), today=now.date())
    if "field" in claim:
        if claim["field"] != "hearing_date":
            return {**verification, "explanation": "This check only verifies hearing-date claims."}
        shared_date = parse_sane_date(claim.get("value"), today=now.date())
        if "hearing_date" in claim and claimed_date != shared_date:
            return {**verification, "explanation": "The reported hearing dates conflict or contain an invalid value (UNKNOWN)."}
        claimed_date = shared_date
    if official_date is None or claimed_date is None:
        return {**verification, "explanation": "The OATH or reported hearing date is missing or invalid (UNKNOWN)."}

    if official_date == claimed_date:
        scope = (" The violation location matches the reported BBL." if subject.get("type") == "bbl"
                 else " This decision verifies only the date.")
        return {
            **verification,
            "result": "verified",
            "official_status": "agrees",
            "explanation": f"OATH agrees: hearing date is {official_date.isoformat()} (unofficial summary of public records)." + scope,
        }

    return {
        **verification,
        "result": "contradicted",
        "official_status": "disagrees",
        "explanation": (
            f"OATH lists hearing date {official_date.isoformat()}, "
            f"which differs from the claimed date {claimed_date.isoformat()}."
        ),
    }
