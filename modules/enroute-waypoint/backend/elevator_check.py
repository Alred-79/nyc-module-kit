"""verify_elevator_out: does an "this elevator is out" report hold up?

A pure function: a Report plus saved inputs in, a Verification out (plan/SHARED.md section 6).
Standard library only, no network, no keys, no model. This one file is what runs in the E2B sandbox,
so it must not import anything else from this module. backend/mta.py builds the inputs.

Rules (our answers to the spec's open design questions):
- The MTA feed lists outages. An elevator that is not listed is "not listed as out", never "working".
- The MTA lists the outage at the time seen        -> verified, official_status "agrees".
- Riders against a feed that does not list it, or with no usable feed:
    3 separate riders within 2 hours                -> verified
    2 separate riders, and the elevator broke down unexpectedly in 4 of the last 6 months -> verified
    anything less                                   -> unverifiable
  Each rider who disagrees cancels one who agrees.
- Two riders say it is not out and nobody else backs the report -> contradicted. The MTA feed alone
  never contradicts a rider.
- A report counts for 4 hours.
"""
import hashlib
import json
from datetime import datetime, timedelta

CHECK_ID = "enroute-waypoint.elevator_out@1"
EXPIRES_AFTER = timedelta(hours=4)
FEED_FRESH = timedelta(minutes=15)       # SHARED rule 2: MTA data is stale after 15 minutes
POSTING_DELAY = timedelta(minutes=30)    # the MTA may record the start a little after a rider saw it
RIDER_WINDOW = timedelta(hours=2)
CLOCK_SKEW = timedelta(minutes=5)
RIDERS_ALONE = 3
RIDERS_WITH_HISTORY = 2
HISTORY_MONTHS = 6
HISTORY_MIN_MONTHS = 4
CONTRADICTING_RIDERS = 2
MIN_PARSE_CONFIDENCE = 0.5

VERIFIED, CONTRADICTED, UNVERIFIABLE = "verified", "contradicted", "unverifiable"
AGREES, DISAGREES, SILENT = "agrees", "disagrees", "silent"


def _time(value):
    """An aware datetime, or None for anything else."""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return parsed if parsed.tzinfo else None


def _dict(value):
    return value if isinstance(value, dict) else {}


def _dicts(value):
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _count(value):
    return value if type(value) is int and value > 0 else 0


def _subject(report):
    key = _dict(report.get("subject_key"))
    return key.get("value") if key.get("type") == "station_equipment_id" else None


def _usable(report):
    """Is this a readable, unflagged claim that an elevator is out?"""
    claim, confidence = _dict(report.get("claim")), report.get("parse_confidence", 1)
    return (report.get("kind") == "elevator_out" and claim.get("field") == "status" and claim.get("value") == "out"
            and isinstance(_subject(report), str) and _time(report.get("observed_at")) is not None
            and isinstance(report.get("reporter"), str) and bool(report["reporter"])
            and isinstance(confidence, (int, float)) and confidence >= MIN_PARSE_CONFIDENCE
            and report.get("state") not in ("flagged", "expired"))


def _feed_status(observed, snapshots):
    """(official_status, snapshot, outage) from saved copies of the MTA feed for this elevator."""
    nearest = None
    for snap in snapshots:
        as_of = _time(snap.get("as_of"))
        if as_of is None:
            continue
        for outage in _dicts(snap.get("outages")):
            start, back = _time(outage.get("starts_at")), _time(outage.get("returns_at"))
            if start is None:
                continue
            if outage.get("planned"):
                covers = back is not None and start <= observed <= back
            else:  # listed as out right now: true at any later copy, or shortly after an earlier one
                covers = start <= observed + POSTING_DELAY and as_of >= observed - FEED_FRESH
            if covers:
                return AGREES, snap, outage
        gap = abs(as_of - observed)
        if gap <= FEED_FRESH and (nearest is None or gap < nearest[0]):
            nearest = (gap, snap)
    return (DISAGREES, nearest[1], None) if nearest else (SILENT, None, None)


def _riders(report, others, observed, now):
    """(riders who say it is out, riders who say it is not, reports used). Counts are the fewest people
    who could be behind the reports: confirmations may come from people who also reported."""
    used, reporters, photos = [], set(), set()
    agree = disagree = 0
    same = [r for r in others if _usable(r) and _subject(r) == _subject(report)
            and r.get("report_id") != report.get("report_id")]
    for r in [report, *same]:
        seen = _time(r["observed_at"])
        if abs(seen - observed) > RIDER_WINDOW or seen > now + CLOCK_SKEW:
            continue
        confirmations = _dict(r.get("confirmations"))
        agree = max(agree, _count(confirmations.get("agree")))
        disagree = max(disagree, _count(confirmations.get("disagree")))
        photo = r.get("media_hash")
        if r["reporter"] in reporters or (photo and photo in photos):
            continue  # the same person, or the same photo sent again
        reporters.add(r["reporter"])
        if photo:
            photos.add(photo)
        used.append(r)
    return max(len(reporters), 1 + agree), disagree, used


def _bad_months(history, observed):
    """Months with an unexpected breakdown among the latest six full months before the report."""
    before = f"{observed.year:04d}-{observed.month:02d}"
    rows = {}
    for row in history:
        month = row.get("month")
        if isinstance(month, str) and month[:7] < before:
            rows[month[:7]] = _count(row.get("unscheduled_outages"))
    latest = sorted(rows)[-HISTORY_MONTHS:]
    return sum(1 for m in latest if rows[m]), latest


def _clock(value):
    return value[11:16]


def verify_elevator_out(report, inputs):
    """Report + saved inputs -> Verification. Never raises on bad input; bad input is unverifiable."""
    report, inputs = _dict(report), _dict(inputs)
    now = _time(inputs.get("now"))
    sources = []

    def done(result, official, explanation):
        seed = json.dumps([report.get("report_id"), CHECK_ID, inputs.get("now"), result], default=str)
        return {
            "verification_id": "ver-" + hashlib.sha256(seed.encode()).hexdigest()[:16],
            "report_id": report.get("report_id"), "check_id": CHECK_ID, "sources": sources,
            "result": result, "official_status": official, "score": _dict(inputs.get("score")),
            "explanation": explanation, "sandbox_run_id": None, "ran_at": inputs.get("now"),
        }

    if now is None:
        return done(UNVERIFIABLE, SILENT, "The check has no valid current time.")
    if not _usable(report):
        return done(UNVERIFIABLE, SILENT, "This is not a readable report that an elevator is out.")
    observed = _time(report["observed_at"])
    if observed > now + CLOCK_SKEW:
        return done(UNVERIFIABLE, SILENT, "The report says it was seen in the future.")
    if now - observed > EXPIRES_AFTER:
        return done(UNVERIFIABLE, SILENT, "The report is more than 4 hours old, so it no longer counts.")

    equipment = _dict(inputs.get("equipment"))
    if equipment.get("equipment_id") != _subject(report):
        return done(UNVERIFIABLE, SILENT, "This elevator is not in the MTA equipment list.")
    if equipment.get("type") != "EL":
        return done(UNVERIFIABLE, SILENT, "This equipment is not an elevator.")

    official, snap, outage = _feed_status(observed, _dicts(inputs.get("snapshots")))
    if snap:
        sources.append({"name": "MTA elevator and escalator outages", "dataset_id": "nyct_ene",
                        "row_ref": _subject(report) if outage else None, "as_of": snap["as_of"]})
    if official == AGREES:
        return done(VERIFIED, AGREES, f"The MTA lists this elevator as out, as of {_clock(snap['as_of'])}.")
    mta = (f"The MTA feed did not list an outage here as of {_clock(snap['as_of'])}" if snap
           else "There is no MTA feed copy close enough to the time seen")

    riders, against, used = _riders(report, _dicts(inputs.get("reports")), observed, now)
    sources.extend({"name": "Replayed report" if r.get("replayed") else "Rider report", "dataset_id": "reports",
                    "row_ref": r.get("report_id"), "as_of": r["observed_at"]} for r in used)
    bad_months, months = _bad_months(_dicts(inputs.get("history")), observed)
    net = riders - against
    people = f"{riders} separate rider{'s' if riders != 1 else ''} reported it out"
    if against:
        people += f" and {against} said it was not"

    if net >= RIDERS_ALONE:
        return done(VERIFIED, official, f"{mta}, but {people} within 2 hours.")
    if net >= RIDERS_WITH_HISTORY and bad_months >= HISTORY_MIN_MONTHS:
        sources.append({"name": "MTA elevator availability by month", "dataset_id": "rc78-7x78",
                        "row_ref": f"{_subject(report)} {months[0]} to {months[-1]}",
                        "as_of": inputs.get("history_as_of")})
        return done(VERIFIED, official, f"{mta}, but {people} within 2 hours, and this elevator broke down "
                                        f"unexpectedly in {bad_months} of the last {len(months)} months on record.")
    if against >= CONTRADICTING_RIDERS and riders == 1:
        return done(CONTRADICTED, official, f"{against} riders said this elevator was not out, "
                                            "and nobody else backs the report.")
    return done(UNVERIFIABLE, official, f"{mta}, and {people}. That is not enough to confirm it either way.")
