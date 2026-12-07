"""Offline Never Default and missed-hearing playbooks."""

from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from foundation import facts  # noqa: E402

try:
    from .verify_summons import MAX_SNAPSHOT_AGE, _parse_instant, parse_sane_date
except ImportError:
    from verify_summons import MAX_SNAPSHOT_AGE, _parse_instant, parse_sane_date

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
PREP_CITE = {
    "rule": "Never Default recommends preparing seven calendar days before the OATH hearing.",
    "url": OATH_HEARINGS,
    "checked_on": "2026-12-07",
}

def _open_deadlines() -> sqlite3.Connection:
    path = Path(os.environ.get("NYC_DEADLINES_DB") or Path.home() / ".nyc-module-kit" / "deadlines.sqlite3")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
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
        """)
    except sqlite3.Error:
        connection.close()
        raise
    return connection


def hearing_plan(
    hearing_date_str: str | None, *, prep_days_before: int = 7, today: date | None = None
) -> dict[str, Any]:
    """Compute planning dates independently of hearing status or eligibility."""
    hearing_on = parse_sane_date(hearing_date_str, today=today)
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


def _deadline_status(due_on: date, today: date) -> str:
    return "passed" if due_on < today else "due" if due_on == today else "upcoming"


def _save_deadline(deadline: dict[str, Any], snapshot_at: datetime) -> tuple[bool, bool]:
    """Store the latest observation and reserve any notification atomically."""
    key = (deadline["user_id"], deadline["key_hash"])
    observed_at = snapshot_at.isoformat(timespec="microseconds")
    with closing(_open_deadlines()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute(
            "SELECT observed_at, payload FROM deadlines WHERE user_id = ? AND key_hash = ?", key
        ).fetchone()
        if existing and existing[0] >= observed_at:
            prior = json.loads(existing[1])
            if existing[0] > observed_at or any(prior[field] != deadline[field] for field in ("run_id", "due_on")):
                return False, False
        else:
            connection.execute(
                """INSERT INTO deadlines VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(user_id, key_hash) DO UPDATE SET
                   observed_at = excluded.observed_at, due_on = excluded.due_on, payload = excluded.payload""",
                (*key, observed_at, deadline["due_on"], json.dumps(deadline)),
            )
        if deadline["playbook_id"] == MISSED_HEARING and deadline["status"] != "passed":
            inserted = connection.execute("INSERT OR IGNORE INTO missed_notifications VALUES (?, ?)", key)
            return True, inserted.rowcount == 1
        return True, False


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
    supplies default_notice_delivered_on from the mailed or hand-delivered notice.
    The caller owns evidence provenance and notification delivery.
    """
    clock = _parse_instant(now) if now is not None else datetime.now(timezone.utc)
    if clock is None:
        return facts.reply(None, "Invalid playbook clock.", [], as_of=now)

    # Preserve the calendar day of an explicitly offset replay clock.
    today = date.fromisoformat(now[:10]) if now is not None else clock.date()
    run_at = now or clock.isoformat()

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
        if status != "DEFAULTED" or result not in (NO_RESULT | DEFAULT_RESULTS) or hearing_on >= today:
            return facts.reply(None, "OATH evidence does not establish a missed hearing in default.", [], as_of=run_at)
        delivered_on = parse_sane_date(trigger.get("default_notice_delivered_on"), today=today)
        if delivered_on is None or not hearing_on <= delivered_on <= today:
            return facts.reply(None, "The default notice mailing or hand-delivery date is UNKNOWN.", [], as_of=run_at)
        due_on = delivered_on + timedelta(days=75)
        cite = FIRST_REQUEST_CITE
        kind = "missed_hearing_first_request"
        urls = [OATH_REOPEN]
        dates = {
            "missed_hearing_on": hearing_on.isoformat(),
            "default_notice_delivered_on": delivered_on.isoformat(),
            "days_remaining": max(0, (due_on - today).days),
            "planning_estimate": {
                "due_on": (hearing_on + timedelta(days=75)).isoformat(),
                "cite": OATH_MISSED_HEARING_CITE,
            },
        }
        source_fact = {
            "kind": "oath_default_notice",
            "place": {},
            "value": {"default_notice_delivered_on": delivered_on.isoformat()},
            "source": f"user:{user_id}",
            "fetched_at": run_at,
        }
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
        "Unofficial summary of public records. OATH decides. Use the official links for your options.",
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
    today = date.fromisoformat(now[:10]) if now is not None else clock.date()
    through = today + timedelta(days=min(horizon_days, (date.max - today).days))
    selected = None if keys is None else {key.lower() for key in keys}
    with closing(_open_deadlines()) as connection:
        rows = connection.execute(
            """SELECT key_hash, payload FROM deadlines
               WHERE user_id = ? AND due_on BETWEEN ? AND ? AND observed_at <= ?
               ORDER BY due_on, key_hash""",
            (user_id, today.isoformat(), through.isoformat(), clock.isoformat(timespec="microseconds")),
        ).fetchall()
    deadlines = [json.loads(payload) for key, payload in rows if selected is None or key in selected]
    for deadline in deadlines:
        deadline["status"] = _deadline_status(date.fromisoformat(deadline["due_on"]), today)
    evidence = [deadline["source_fact"] for deadline in deadlines]
    # An empty query result comes from the local index, rather than missing OATH evidence.
    reply = facts.reply(deadlines, "Stored deadlines in the requested date range.", evidence, as_of=now or clock.isoformat())
    return {**reply, "answer": deadlines}
