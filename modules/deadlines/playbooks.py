"""Offline Never Default and missed-hearing playbooks."""

from __future__ import annotations

from collections.abc import Mapping
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path
import re
import sqlite3
from statistics import median
import sys
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from foundation import facts  # noqa: E402

try:
    from .verify_summons import MAX_SNAPSHOT_AGE, _parse_instant, _ticket_number, derive_bbl, parse_sane_date, verify_summons
except ImportError:
    from verify_summons import MAX_SNAPSHOT_AGE, _parse_instant, _ticket_number, derive_bbl, parse_sane_date, verify_summons

DATASET = "jz4z-kudi"
NEVER_DEFAULT = "oath-never-default"
MISSED_HEARING = "oath-missed-hearing"
UPCOMING_STATUSES = {"NEW ISSUANCE", "RESCHEDULED"}
DEFAULT_RESULTS = {"DEFAULT", "DEFAULTED", "DEFAULT/NO APPEARNCE", "DEFAULT/ NO APPEARANCE"}
NO_RESULT = {"", "NONE"}
OATH_HEARINGS = "https://www.nyc.gov/site/oath/hearings/hearings-frequently-asked-questions.page"
OATH_RESCHEDULE = "https://www.nyc.gov/site/oath/hearings/reschedule-upcoming-hearing.page"
OATH_REOPEN = "https://www.nyc.gov/site/oath/hearings/reopen-a-missed-hearing-default-online.page"
OATH_MISSED_HEARING_CITE = {
    "rule": "Planning estimate from the missed hearing date described in the OATH FAQ.",
    "url": "https://www.nyc.gov/site/oath/hearings/missed-hearings-default-frequently-asked-questions.page",
    "checked_on": "2026-12-07",
}
FIRST_REQUEST_CITE = {
    "rule": "48 RCNY section 6-21(b) measures the first-request window from mailing or hand delivery of the default decision.",
    "url": "https://www.nyc.gov/site/oath/hearings/subchapter-e-defaults.page",
    "checked_on": "2026-12-07",
}
COMPUTATION_CITE = {
    "rule": "48 RCNY section 6-04(a) excludes the start day and extends weekends and legal holidays.",
    "url": "https://www.nyc.gov/site/oath/hearings/subchapter-a-general-matters.page",
    "checked_on": "2026-12-07",
}
PREP_CITE = {
    "rule": "Never Default recommends preparing seven calendar days before the OATH hearing.",
    "url": OATH_HEARINGS,
    "checked_on": "2026-12-07",
}

try:
    NEW_YORK = ZoneInfo("America/New_York")
except ZoneInfoNotFoundError:
    NEW_YORK = None


def _ny_day(clock: datetime) -> date | None:
    if NEW_YORK is not None:
        try:
            return clock.astimezone(NEW_YORK).date()
        except OverflowError:
            return None
    if clock.year < 2007:
        return None
    # Minimal fallback for hosts without IANA data. Under 15 USC 260a, NYC
    # changes at 07:00 UTC on the second March Sunday and 06:00 UTC on the
    # first November Sunday. These rules took effect in 2007.
    march = datetime(clock.year, 3, 8, 7, tzinfo=timezone.utc)
    november = datetime(clock.year, 11, 1, 6, tzinfo=timezone.utc)
    spring = march + timedelta(days=(6 - march.weekday()) % 7)
    autumn = november + timedelta(days=(6 - november.weekday()) % 7)
    return (clock - timedelta(hours=4 if spring <= clock < autumn else 5)).date()


def _first_request_due(notice_on: date, calendar: Any) -> date | None:
    """Require a trusted complete legal-holiday calendar for the days consulted."""
    if not isinstance(calendar, Mapping) or not isinstance(calendar.get("holidays"), (list, tuple)):
        return None
    try:
        start = date.fromisoformat(calendar["valid_from"])
        end = date.fromisoformat(calendar["valid_through"])
        holidays = {date.fromisoformat(day) for day in calendar["holidays"]}
    except (KeyError, TypeError, ValueError):
        return None
    # Section 6-21(b) already measures from mailing or hand delivery.
    # Section 6-04(a) extends the last day only.
    if (date.max - notice_on).days < 75:
        return None
    due = notice_on + timedelta(days=75)
    while start <= due <= end:
        if due.weekday() < 5 and due not in holidays:
            return due
        if due == date.max:
            break
        due += timedelta(days=1)
    return None

def _open_deadlines() -> sqlite3.Connection:
    path = Path(os.environ.get("NYC_DEADLINES_DB") or Path.home() / ".nyc-module-kit" / "deadlines.sqlite3")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        _initialize_deadlines(connection)
    except sqlite3.Error:
        connection.close()
        raise
    return connection


def _initialize_deadlines(connection: sqlite3.Connection) -> None:
    connection.executescript("""
            CREATE TABLE IF NOT EXISTS deadlines (
                user_id TEXT NOT NULL, key_hash TEXT NOT NULL, observed_at TEXT NOT NULL,
                due_on TEXT NOT NULL, payload TEXT NOT NULL,
                PRIMARY KEY (user_id, key_hash)
            );
            CREATE TABLE IF NOT EXISTS missed_notifications (
                user_id TEXT NOT NULL, key_hash TEXT NOT NULL,
                PRIMARY KEY (user_id, key_hash)
            );
            CREATE TABLE IF NOT EXISTS deadline_event_delivery (
                event_id TEXT PRIMARY KEY, available_at TEXT NOT NULL,
                lease_token TEXT, delivered INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS withheld_deadlines (
                user_id TEXT NOT NULL, key_hash TEXT NOT NULL, observed_at TEXT NOT NULL,
                PRIMARY KEY (user_id, key_hash)
            );
        """)


def hearing_plan(
    hearing_date_str: str | None, *, prep_days_before: int = 7, today: date | None = None
) -> dict[str, Any]:
    """Compute planning dates independently of hearing status or eligibility."""
    today = today or _ny_day(datetime.now(timezone.utc))
    hearing_on = parse_sane_date(hearing_date_str, today=today) if today is not None else None
    if hearing_on is None:
        return {
            "hearing_on": facts.UNKNOWN,
            "prep_by": facts.UNKNOWN,
            "missed_window_ends": facts.UNKNOWN,
            "cite": OATH_MISSED_HEARING_CITE,
        }
    return {
        "hearing_on": hearing_on.isoformat(),
        "prep_by": (hearing_on - timedelta(days=prep_days_before)).isoformat(),
        "missed_window_ends": (hearing_on + timedelta(days=75)).isoformat(),
        "cite": OATH_MISSED_HEARING_CITE,
    }


def _oath_code(value: Any) -> str | None:
    if value is None:
        return ""
    return value.strip().upper() if isinstance(value, str) else None


def _confirms_default(status: str | None, result: str | None) -> bool:
    return status == "DEFAULTED" and result in (NO_RESULT | DEFAULT_RESULTS)


def _deadline_status(due_on: date, today: date) -> str:
    return "passed" if due_on < today else "due" if due_on == today else "upcoming"


def _store_deadline(
    connection: sqlite3.Connection, deadline: dict[str, Any], snapshot_at: datetime
) -> tuple[str | None, bool]:
    """Update a deadline inside the caller's transaction."""
    key = (deadline["user_id"], deadline["key_hash"])
    observed_at = snapshot_at.isoformat(timespec="microseconds")
    withheld = connection.execute(
        "SELECT observed_at FROM withheld_deadlines WHERE user_id = ? AND key_hash = ?", key
    ).fetchone()
    if withheld and (
        withheld[0] > observed_at
        or (withheld[0] == observed_at and deadline["playbook_id"] == NEVER_DEFAULT)
    ):
        return None, False
    existing = connection.execute(
        "SELECT observed_at, payload FROM deadlines WHERE user_id = ? AND key_hash = ?", key
    ).fetchone()
    prior = json.loads(existing[1]) if existing else None
    if existing and existing[0] > observed_at:
        return None, False
    deadline_revised = False
    if prior and deadline["playbook_id"] == MISSED_HEARING and prior["run_id"] == deadline["run_id"]:
        prior_fact, current_fact = prior["source_fact"], deadline["source_fact"]
        previous_version = prior_fact.get("known_at", "")
        version = current_fact.get("known_at", "")
        notice_updated = version > previous_version
        prior_values = {"first_request_eligibility": facts.UNKNOWN, **prior_fact["value"]}
        if version < previous_version or (not notice_updated and prior_values != current_fact["value"]):
            return None, False
        # The reviewed calendar can also correct a deadline for unchanged
        # notice evidence, including deadlines saved before §6-04 support.
        deadline_revised = notice_updated or prior["due_on"] != deadline["due_on"]
    if existing and existing[0] == observed_at and not deadline_revised:
        prior_place = prior["source_fact"]["place"]
        place = deadline["source_fact"]["place"]
        if any(prior[field] != deadline[field] for field in ("run_id", "due_on")) or (
            prior_place and place and prior_place != place
        ):
            if place and deadline["playbook_id"] == NEVER_DEFAULT:
                _withhold_deadline(connection, *key, snapshot_at)
            return None, False
        if place and not prior_place:
            connection.execute(
                "UPDATE deadlines SET payload = ? WHERE user_id = ? AND key_hash = ?",
                (json.dumps(deadline), *key),
            )
    else:
        connection.execute(
            """INSERT INTO deadlines VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(user_id, key_hash) DO UPDATE SET
               observed_at = excluded.observed_at, due_on = excluded.due_on, payload = excluded.payload""",
            (*key, observed_at, deadline["due_on"], json.dumps(deadline)),
        )
    connection.execute("DELETE FROM withheld_deadlines WHERE user_id = ? AND key_hash = ?", key)
    if prior is None:
        change = "new"
    elif deadline["playbook_id"] == NEVER_DEFAULT and prior["run_id"] != deadline["run_id"] and (
        prior["playbook_id"] == NEVER_DEFAULT or deadline["source_fact"]["value"]["hearing_status"] == "RESCHEDULED"
    ):
        change = "rescheduled"
    else:
        change = "unchanged" if prior["run_id"] == deadline["run_id"] and not deadline_revised else "updated"
    if deadline["playbook_id"] == MISSED_HEARING and deadline["status"] != "passed":
        inserted = connection.execute("INSERT OR IGNORE INTO missed_notifications VALUES (?, ?)", key)
        return change, inserted.rowcount == 1
    return change, False


def _save_deadline(deadline: dict[str, Any], snapshot_at: datetime) -> tuple[bool, bool]:
    with closing(_open_deadlines()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        change, notified = _store_deadline(connection, deadline, snapshot_at)
        return change is not None, notified


def run_playbook(
    playbook_id: str,
    trigger: dict[str, Any],
    *,
    user_id: str,
    goal_id: str | None = None,
    now: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Plan from one confirmed OATH observation in the flat trigger.

    The caller supplies source, as_of, hearing_date, hearing_status, optional
    hearing_result, and the consented summons key_hash (a SHA-256 hex digest).
    It flags conflicting observations with ambiguous=True. For defaults it
    supplies the notice date, default_notice_recorded_at when available, and
    holiday_calendar with complete reviewed coverage (valid_from,
    valid_through, holidays). The caller owns provenance and delivery.
    """
    clock = _parse_instant(now) if now is not None else datetime.now(timezone.utc)
    if clock is None:
        return facts.reply(None, "Invalid playbook clock.", [], as_of=now)

    today = _ny_day(clock)
    run_at = now or clock.isoformat()
    if today is None:
        return facts.reply(None, "New York calendar date is UNKNOWN.", [], as_of=run_at)

    if playbook_id not in (NEVER_DEFAULT, MISSED_HEARING):
        return facts.reply(None, "Unknown OATH playbook.", [], as_of=run_at)
    if trigger.get("source") != DATASET or trigger.get("ambiguous", False) is not False:
        return facts.reply(None, "Unconfirmed or ambiguous OATH evidence.", [], as_of=run_at)
    snapshot_at = _parse_instant(trigger.get("as_of"))
    if snapshot_at is None or snapshot_at > clock:
        return facts.reply(None, "Missing or invalid OATH snapshot time.", [], as_of=run_at)
    if clock - snapshot_at > MAX_SNAPSHOT_AGE:
        return {
            **facts.reply(None, "OATH snapshot is older than 48 hours.", [], as_of=run_at),
            "status": "stale",
        }

    key_hash = trigger.get("key_hash")
    if not isinstance(key_hash, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", key_hash):
        return facts.reply(None, "Missing consented summons key hash.", [], as_of=run_at)
    key_hash = key_hash.lower()
    if not isinstance(user_id, str) or not user_id.strip():
        return facts.reply(None, "Missing user for the summons.", [], as_of=run_at)

    hearing_on = parse_sane_date(trigger.get("hearing_date"), today=today)
    status = _oath_code(trigger.get("hearing_status"))
    result = _oath_code(trigger.get("hearing_result"))
    if hearing_on is None:
        return facts.reply(None, "Missing or invalid OATH hearing date.", [], as_of=run_at)

    source_fact = {
        "kind": "oath_hearing",
        "place": {},
        "value": {"hearing_on": hearing_on.isoformat(), "hearing_status": status, "hearing_result": result},
        "source": DATASET,
        "fetched_at": trigger["as_of"],
    }
    evidence = [source_fact]
    run_id = f"run_{playbook_id}_{key_hash}_{hearing_on.isoformat()}"
    notification_due = False
    if playbook_id == NEVER_DEFAULT:
        if status not in UPCOMING_STATUSES or result not in NO_RESULT or hearing_on <= today:
            return facts.reply(None, "OATH evidence does not establish an upcoming hearing.", [], as_of=run_at)
        due_on = hearing_on - timedelta(days=7)
        cite = PREP_CITE
        kind = "hearing_preparation"
        urls = [OATH_HEARINGS, OATH_RESCHEDULE]
        dates = {"prepare_by": due_on.isoformat(), "hearing_on": hearing_on.isoformat()}
    else:
        if not _confirms_default(status, result) or hearing_on >= today:
            return facts.reply(None, "OATH evidence does not establish a missed hearing in default.", [], as_of=run_at)
        delivered_on = parse_sane_date(trigger.get("default_notice_delivered_on"), today=today)
        if delivered_on is None or not hearing_on <= delivered_on <= today:
            return facts.reply(None, "The default notice mailing or hand-delivery date is UNKNOWN.", [], as_of=run_at)
        history = trigger.get("reopening_history")
        if history == "previously_granted":
            return facts.reply(None, "A prior reopening was granted. Contact OATH about options for a later default.", [], as_of=run_at)
        eligibility = "first_request_confirmed" if history == "first_request_confirmed" else facts.UNKNOWN
        raw_recorded_at = trigger.get("default_notice_recorded_at")
        recorded_at = _parse_instant(raw_recorded_at)
        if raw_recorded_at is not None and (
            recorded_at is None or recorded_at > clock
            or (recorded_on := _ny_day(recorded_at)) is None or recorded_on < delivered_on
        ):
            return facts.reply(None, "Default notice evidence has an invalid recording time.", [], as_of=run_at)
        due_on = _first_request_due(delivered_on, trigger.get("holiday_calendar"))
        if due_on is None:
            return facts.reply(None, "The first-request deadline is UNKNOWN without verified legal-holiday coverage.", [], as_of=run_at)
        cite = FIRST_REQUEST_CITE
        kind = "missed_hearing_first_request"
        urls = [OATH_REOPEN]
        dates = {
            "missed_hearing_on": hearing_on.isoformat(),
            "default_notice_delivered_on": delivered_on.isoformat(),
            "days_remaining": max(0, (due_on - today).days),
            "first_request_eligibility": eligibility,
            "time_computation_cite": COMPUTATION_CITE,
            "planning_estimate": {
                "due_on": (hearing_on + timedelta(days=75)).isoformat(),
                "cite": OATH_MISSED_HEARING_CITE,
            },
        }
        source_fact = {
            "kind": "oath_default_notice",
            "place": {},
            "value": {"default_notice_delivered_on": delivered_on.isoformat(), "first_request_eligibility": eligibility},
            "source": f"user:{user_id}",
            "fetched_at": recorded_at.isoformat() if recorded_at is not None else run_at,
        }
        if recorded_at is not None:
            source_fact["known_at"] = recorded_at.isoformat(timespec="microseconds")
        evidence.append(source_fact)

    deadline = {
        "deadline_id": "deadline_" + sha256(json.dumps([user_id, key_hash, kind]).encode()).hexdigest(),
        "user_id": user_id,
        "key_type": "summons_number",
        "key_hash": key_hash,
        "kind": kind,
        "due_on": due_on.isoformat(),
        "source_fact": source_fact,
        "cite": cite,
        "confidence": "possible",
        "status": _deadline_status(due_on, today),
        "playbook_id": playbook_id,
        "run_id": run_id,
    }
    if not dry_run:
        accepted, notification_due = _save_deadline(deadline, snapshot_at)
        if not accepted:
            return facts.reply(None, "The OATH observation is older than or conflicts with stored evidence.", [], as_of=run_at)
    reason = "Unofficial summary of public records. OATH decides. Use the official links for your options."
    if playbook_id == MISSED_HEARING and dates["first_request_eligibility"] == facts.UNKNOWN:
        reason += " The date applies only if this is your first request. Reopening history is UNKNOWN."
    return facts.reply(
        {
            "run_id": run_id,
            "deadlines": [deadline],
            "action_ids": [],
            "status": "dry_run" if dry_run else "ok",
            "dates": dates,
            "handoff_urls": urls,
            "notification_due": notification_due,
        },
        reason,
        evidence,
        as_of=run_at,
    )


def deadlines_for(
    user_id: str,
    *,
    keys: list[str] | None = None,
    horizon_days: int = 90,
    now: str | None = None,
) -> dict[str, Any]:
    """List this user's due and upcoming deadlines through an inclusive horizon."""
    clock = _parse_instant(now) if now is not None else datetime.now(timezone.utc)
    if (
        clock is None or not isinstance(user_id, str) or not user_id.strip()
        or type(horizon_days) is not int or horizon_days < 0
        or (keys is not None and (not isinstance(keys, list) or not all(
            isinstance(key, str) and re.fullmatch(r"[a-fA-F0-9]{64}", key) for key in keys
        )))
    ):
        return facts.reply(None, "Invalid deadline query.", [], as_of=now)
    today = _ny_day(clock)
    if today is None:
        return facts.reply(None, "New York calendar date is UNKNOWN.", [], as_of=now or clock.isoformat())
    through = today + timedelta(days=min(horizon_days, (date.max - today).days))
    selected = None if keys is None else {key.lower() for key in keys}
    as_of = clock.isoformat(timespec="microseconds")
    with closing(_open_deadlines()) as connection:
        rows = connection.execute(
            """SELECT key_hash, payload FROM deadlines AS d
               WHERE user_id = ? AND due_on BETWEEN ? AND ? AND observed_at <= ?
               AND COALESCE(json_extract(payload, '$.source_fact.known_at'), '') <= ?
               AND NOT EXISTS (SELECT 1 FROM withheld_deadlines AS w
                               WHERE w.user_id = d.user_id AND w.key_hash = d.key_hash
                               AND w.observed_at >= d.observed_at)
               ORDER BY due_on, key_hash""",
            (user_id, today.isoformat(), through.isoformat(), as_of, as_of),
        ).fetchall()
    deadlines = [json.loads(payload) for key, payload in rows if selected is None or key in selected]
    for deadline in deadlines:
        deadline["status"] = _deadline_status(date.fromisoformat(deadline["due_on"]), today)
    evidence = [deadline["source_fact"] for deadline in deadlines]
    # An empty query result comes from the local index, rather than missing OATH evidence.
    reply = facts.reply(deadlines, "Stored deadlines in the requested date range.", evidence, as_of=now or clock.isoformat())
    return {**reply, "answer": deadlines}


def _consented_bbls(watches, clock):
    matched = {}
    for watch in watches:
        if not isinstance(watch, dict) or watch.get("key_type") != "bbl" or watch.get("active", True) is not True:
            continue
        bbl, owner = watch.get("key_value"), watch.get("owner")
        consent = _parse_instant(watch.get("consent_at"))
        expiry = _parse_instant(watch.get("expires_at"))
        if (
            not isinstance(bbl, str) or not re.fullmatch(r"[1-5][0-9]{9}", bbl)
            or not isinstance(owner, str) or not owner.strip()
            or consent is None or consent > clock
            or (watch.get("expires_at") is not None and (expiry is None or expiry <= clock))
        ):
            continue
        matched.setdefault(bbl, set()).add(owner)
    return matched


def _summons_hash(secret, ticket):
    return hmac.new(secret, b"oath-summons:" + ticket.encode("utf-8"), sha256).hexdigest()


def _withhold_deadline(connection, user_id, key_hash, observed):
    stamp = observed.isoformat(timespec="microseconds")
    cursor = connection.execute(
        """INSERT INTO withheld_deadlines
           SELECT ?, ?, ? WHERE NOT EXISTS (
               SELECT 1 FROM deadlines WHERE user_id = ? AND key_hash = ? AND observed_at > ?
           )
           ON CONFLICT(user_id, key_hash) DO UPDATE SET observed_at = excluded.observed_at
           WHERE excluded.observed_at >= withheld_deadlines.observed_at""",
        (user_id, key_hash, stamp, user_id, key_hash, stamp),
    )
    return cursor.rowcount == 1


def _overnight(connection, snapshot, watches, now, key_secret, default_notices=None, holiday_calendar=None):
    clock = _parse_instant(now)
    as_of = snapshot.get("as_of")
    observed = _parse_instant(as_of)
    rows = snapshot.get("oath_rows")
    if (
        clock is None or observed is None or not isinstance(rows, list)
        or (snapshot.get("dataset_id") != DATASET and snapshot.get("origin") != "synthetic")
        or not isinstance(key_secret, bytes) or len(key_secret) < 32
    ):
        raise ValueError("Overnight checks require an OATH snapshot, replay clock and stable secret.")
    if observed > clock or clock - observed > MAX_SNAPSHOT_AGE:
        return {"status": "unusable_snapshot", "changes": []}
    by_bbl = _consented_bbls(watches, clock)
    by_ticket = {}
    for row in rows:
        if isinstance(row, dict) and (ticket := _ticket_number(row.get("ticket_number"))):
            by_ticket.setdefault(ticket, []).append(row)

    changes = []
    unknown_defaults = []
    today = _ny_day(clock)
    if today is None:
        return {"status": "unusable_clock", "changes": []}
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        for ticket, matches in sorted(by_ticket.items()):
            locations = {derive_bbl(row) for row in matches} - {None}
            watched = locations & by_bbl.keys()
            if not watched:
                continue
            key_hash = _summons_hash(key_secret, ticket)
            bbl = next(iter(watched))
            date_value = matches[0].get("hearing_date")
            statuses = {(_oath_code(row.get("hearing_status")), _oath_code(row.get("hearing_result"))) for row in matches}
            report = {"subject_key": {"type": "bbl", "value": bbl},
                      "claim": {"summons_number": ticket, "hearing_date": date_value}}
            verified = verify_summons(report, {"oath_rows": matches, "as_of": as_of, "now": now})
            if len(locations) != 1 or len(statuses) != 1 or verified["result"] != "verified":
                for location in watched:
                    for user_id in by_bbl[location]:
                        _withhold_deadline(connection, user_id, key_hash, observed)
                continue
            status, result = next(iter(statuses))
            hearing_on = parse_sane_date(date_value, today=today)
            missed = _confirms_default(status, result) and hearing_on is not None and hearing_on < today
            playbook_id = MISSED_HEARING if missed else NEVER_DEFAULT
            for user_id in sorted(by_bbl[bbl]):
                trigger = {
                    "source": DATASET, "as_of": as_of, "key_hash": key_hash, "hearing_date": date_value,
                    "hearing_status": status, "hearing_result": result,
                }
                if missed:
                    notice = (default_notices or {}).get((user_id, key_hash))
                    if (
                        isinstance(notice, dict) and notice.get("source") == f"user:{user_id}"
                        and parse_sane_date(notice.get("missed_hearing_on"), today=today) == hearing_on
                    ):
                        trigger["default_notice_delivered_on"] = notice.get("default_notice_delivered_on")
                        trigger["default_notice_recorded_at"] = notice.get("recorded_at")
                        trigger["reopening_history"] = notice.get("reopening_history")
                    trigger["holiday_calendar"] = holiday_calendar
                reply = run_playbook(playbook_id, trigger, user_id=user_id, now=now, dry_run=True)
                if reply["answer"] == facts.UNKNOWN:
                    withheld = _withhold_deadline(connection, user_id, key_hash, observed)
                    if missed and withheld:
                        unknown_defaults.append({
                            "user_id": user_id, "key_hash": key_hash, "hearing_on": hearing_on.isoformat(),
                            "deadline": facts.UNKNOWN, "notification_due": False, "reason": reply["reason"],
                        })
                    continue
                answer = reply["answer"]
                deadline = answer["deadlines"][0]
                deadline["source_fact"]["place"] = {"bbl": bbl}
                change, notification_due = _store_deadline(connection, deadline, observed)
                if change is not None and (change != "unchanged" or notification_due):
                    item = {"change": change, "hearing_on": hearing_on.isoformat(), "deadline": deadline}
                    if missed:
                        item["notification_due"] = notification_due
                        item["handoff_urls"] = answer["handoff_urls"]
                        item["first_request_eligibility"] = answer["dates"]["first_request_eligibility"]
                        item["reason"] = reply["reason"]
                    changes.append(item)
    result = {"status": "ok", "changes": changes}
    if unknown_defaults:
        result["unknown_defaults"] = unknown_defaults
    return result


def run_overnight_checks(snapshot, watches, *, now: str, key_secret: bytes, default_notices=None, holiday_calendar=None):
    """Match saved rows to active, consented BBL subscriptions and store deadlines.

    Watches must be resolved to individual user owners by the caller. Snapshot
    tickets must be comparable across runs. The secret stays outside SQLite.

    Only pass default_notices from a trusted notice source, keyed by
    (user_id, summons key_hash). Each entry identifies the source as
    "user:<user_id>", the missed_hearing_on and default_notice_delivered_on.
    Notice corrections require a newer recorded_at independent of the OATH
    publication time. Pass reopening_history only when known, and a trusted
    holiday_calendar covering the filing date.
    OATH snapshot rows cannot supply a notice date. Notification flags reserve
    a notice in SQLite. The caller owns delivery and any ledger proposal.
    """
    if default_notices is not None and not isinstance(default_notices, Mapping):
        raise ValueError("Trusted default notices must be supplied as a keyed mapping.")
    with closing(_open_deadlines()) as connection:
        return _overnight(connection, snapshot, watches, now, key_secret, default_notices, holiday_calendar)


def reserve_deadline_events(watches, *, now: str, horizon_days: int = 1, limit: int = 100):
    """Lease pending deadline.due envelopes for five minutes without publishing."""
    clock = _parse_instant(now)
    if clock is None or type(horizon_days) is not int or not 0 <= horizon_days <= 90 or type(limit) is not int or limit < 1:
        raise ValueError("Invalid deadline event reservation.")
    today = _ny_day(clock)
    if today is None:
        raise ValueError("New York calendar date is UNKNOWN.")
    through = today + timedelta(days=min(horizon_days, (date.max - today).days))
    active = _consented_bbls(watches, clock)
    current = clock.isoformat(timespec="microseconds")
    expires = (clock + timedelta(minutes=5)).isoformat(timespec="microseconds")
    earliest = (clock - MAX_SNAPSHOT_AGE).isoformat(timespec="microseconds")
    events = []
    with closing(_open_deadlines()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        rows = connection.execute(
            """SELECT payload FROM deadlines AS d WHERE due_on BETWEEN ? AND ?
               AND observed_at BETWEEN ? AND ?
               AND NOT EXISTS (SELECT 1 FROM withheld_deadlines AS w
                               WHERE w.user_id = d.user_id AND w.key_hash = d.key_hash
                               AND w.observed_at >= d.observed_at)
               ORDER BY due_on, user_id, key_hash""",
            (today.isoformat(), through.isoformat(), earliest, current),
        )
        for (payload,) in rows:
            deadline = json.loads(payload)
            bbl = deadline["source_fact"]["place"].get("bbl")
            if deadline["playbook_id"] != NEVER_DEFAULT or deadline["user_id"] not in active.get(bbl, ()):
                continue
            event_id = sha256(f"deadline.due:{deadline['deadline_id']}:{deadline['run_id']}".encode()).hexdigest()
            token = uuid4().hex
            cursor = connection.execute(
                """INSERT INTO deadline_event_delivery (event_id, available_at, lease_token) VALUES (?, ?, ?)
                   ON CONFLICT(event_id) DO UPDATE SET available_at = excluded.available_at,
                   lease_token = excluded.lease_token
                   WHERE delivered = 0 AND available_at <= ?""",
                (event_id, expires, token, current),
            )
            if cursor.rowcount:
                deadline["status"] = _deadline_status(date.fromisoformat(deadline["due_on"]), today)
                events.append({"event_id": event_id, "lease_token": token, "topic": "deadline.due", "payload": deadline})
                if len(events) == limit:
                    break
    return events


def finish_deadline_event(event_id: str, lease_token: str, *, delivered: bool, now: str) -> bool:
    """Acknowledge durable bus acceptance or schedule a retry in one minute."""
    clock = _parse_instant(now)
    if clock is None or type(delivered) is not bool or not isinstance(lease_token, str) or not lease_token:
        raise ValueError("Invalid deadline event acknowledgement.")
    available = (clock + timedelta(minutes=1)).isoformat(timespec="microseconds")
    with closing(_open_deadlines()) as connection, connection:
        cursor = connection.execute(
            """UPDATE deadline_event_delivery SET available_at = ?, lease_token = NULL, delivered = ?
               WHERE event_id = ? AND lease_token = ? AND delivered = 0""",
            (available, int(delivered), event_id, lease_token),
        )
        return cursor.rowcount == 1


def backtest_lead_time(frames, watches, labels, *, key_secret: bytes):
    """Score first detection against independently labelled synthetic hearing dates."""
    detected = {}
    with closing(sqlite3.connect(":memory:")) as connection:
        _initialize_deadlines(connection)
        for frame in sorted(frames, key=lambda item: _parse_instant(item["now"])):
            snapshot, now = frame["snapshot"], frame["now"]
            if snapshot.get("origin") != "synthetic":
                raise ValueError("This backtest accepts only labelled synthetic snapshots.")
            for item in _overnight(connection, snapshot, watches, now, key_secret)["changes"]:
                deadline = item["deadline"]
                if deadline["playbook_id"] != NEVER_DEFAULT:
                    continue
                key = (deadline["user_id"], deadline["key_hash"], item["hearing_on"])
                detected.setdefault(key, _ny_day(_parse_instant(now)))
    lead_days = []
    for label in labels:
        hearing = date.fromisoformat(label["hearing_on"])
        observed = detected.get((label["user_id"], _summons_hash(key_secret, label["ticket_number"]), hearing.isoformat()))
        if observed is not None:
            lead_days.append((hearing - observed).days)
    return {
        "origin": "synthetic", "labelled": len(labels), "detected": len(lead_days),
        "before_hearing": sum(days > 0 for days in lead_days),
        "median_lead_days": median(lead_days) if lead_days else None,
    }
