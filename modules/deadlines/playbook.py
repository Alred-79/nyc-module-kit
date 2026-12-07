"""Deterministic OATH hearing dates from cited, sanitized facts."""
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import re
from uuid import uuid4
from zoneinfo import ZoneInfo


OATH_MISSED_HEARING_RULE = "https://www.nyc.gov/site/oath/hearings/missed-hearings-default-frequently-asked-questions.page"
OATH_CASE_STATUS = "https://data.cityofnewyork.us/d/jz4z-kudi"
NYC = ZoneInfo("America/New_York")


def _date(value):
    return date.fromisoformat(value)


class DeadlineBook:
    """Offline state for the two OATH dates; persistent storage belongs to host."""

    def __init__(self):
        self._items = {}
        self._emitted = set()

    def run_playbook(self, playbook_id, trigger, *, user_id, goal_id=None, now=None, dry_run=False):
        if playbook_id != "oath-never-default":
            raise ValueError("unsupported playbook")
        if not user_id or not isinstance(trigger, dict):
            raise ValueError("user and sanitized trigger required")
        current = datetime.fromisoformat(now.replace("Z", "+00:00")) if now else datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        today = current.astimezone(NYC).date()
        key_hash = trigger.get("key_hash")
        hearing_on = _date(trigger["hearing_date"])
        if not isinstance(key_hash, str) or not re.fullmatch(r"hmac-sha256:[0-9a-f]{64}", key_hash):
            raise ValueError("keyed summons hash required")
        if not isinstance(trigger.get("row_ref"), str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", trigger["row_ref"]):
            raise ValueError("opaque OATH row reference required")
        if not trigger.get("as_of"):
            raise ValueError("dated OATH evidence required")
        fetched = datetime.fromisoformat(trigger["as_of"].replace("Z", "+00:00"))
        if fetched.tzinfo is None or current.tzinfo is None or not timedelta(0) <= current - fetched <= timedelta(days=2):
            raise ValueError("OATH evidence must be fresh and timezone-aware")
        previous = self._items.get((user_id, key_hash, "oath_hearing"))
        if previous:
            previous_as_of = datetime.fromisoformat(previous["source_fact"]["as_of"].replace("Z", "+00:00"))
            if fetched < previous_as_of:
                raise ValueError("older OATH evidence cannot replace newer deadline state")
        run_id = str(uuid4())
        common = dict(user_id=user_id, key_type="summons_number", key_hash=key_hash,
                      place_id=trigger.get("place_id"), source_fact={"dataset_id": "jz4z-kudi",
                      "row_ref": trigger["row_ref"], "as_of": trigger["as_of"]},
                      confidence="high", playbook_id=playbook_id, run_id=run_id)
        hearing = dict(common, deadline_id=str(uuid4()), kind="oath_hearing",
                       due_on=hearing_on.isoformat(), cite=OATH_CASE_STATUS,
                       status="passed" if hearing_on < today else "due" if hearing_on == today else "upcoming")
        deadlines = [hearing]
        # A missing row or an unconfirmed default is never enough to infer a filing window.
        confirmed_default = (trigger.get("official_status") == "default"
                             and trigger.get("prior_reopen_request") is False)
        if confirmed_default:
            missed_on = _date(trigger["missed_hearing_date"])
            if missed_on != hearing_on or missed_on > today:
                raise ValueError("missed date must match a past or current cited hearing date")
            due_on = missed_on + timedelta(days=75)
            reopen = dict(common, deadline_id=str(uuid4()), kind="oath_reopen_request",
                          opens_on=missed_on.isoformat(), due_on=due_on.isoformat(),
                          cite=OATH_MISSED_HEARING_RULE,
                          confidence="possible",
                          status="passed" if due_on < today else "due" if due_on == today else "upcoming")
            deadlines.append(reopen)
        if not dry_run:
            # Reconcile this summons' reopen window with the latest trusted status.
            # A stale default must not remain queryable or emit a due event.
            reopen_key = (user_id, key_hash, "oath_reopen_request")
            if not confirmed_default:
                self._items.pop(reopen_key, None)
                self._emitted = {identity for identity in self._emitted
                                 if identity[:3] != reopen_key}
            for deadline in deadlines:
                # The same person's summons and kind has one current deadline.
                self._items[(user_id, key_hash, deadline["kind"])] = deadline
        return {"run_id": run_id, "deadlines": deepcopy(deadlines), "action_ids": [],
                "status": "dry_run" if dry_run else "recorded"}

    def deadlines_for(self, user_id, *, keys=None, horizon_days=90, now=None):
        current = datetime.fromisoformat(now.replace("Z", "+00:00")) if now else datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        today = current.astimezone(NYC).date()
        if not isinstance(horizon_days, int) or isinstance(horizon_days, bool) or horizon_days < 0:
            raise ValueError("invalid horizon")
        allowed = set(keys) if keys is not None else None
        return deepcopy([item for (owner, key, _), item in self._items.items()
                         if owner == user_id and (allowed is None or key in allowed)
                         and today <= _date(item["due_on"]) <= today + timedelta(days=horizon_days)])

    def due_events(self, *, now=None, lead_days=7):
        """Return unacknowledged deadline.due payloads for host publication.

        A changed deadline gets a fresh deadline_id and can generate a new
        event. This process-local dedupe is replaced by durable state in cloud.
        """
        current = datetime.fromisoformat(now.replace("Z", "+00:00")) if now else datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        if isinstance(lead_days, bool) or not isinstance(lead_days, int) or not 0 <= lead_days <= 90:
            raise ValueError("lead_days must be 0..90")
        today = current.astimezone(NYC).date()
        events = []
        for item in self._items.values():
            due = _date(item["due_on"])
            identity = (item["user_id"], item["key_hash"], item["kind"], item["due_on"])
            if today <= due <= today + timedelta(days=lead_days) and identity not in self._emitted:
                events.append(deepcopy(item))
        return events

    def ack_due(self, deadline_id):
        """Host calls only after its bus confirms publication."""
        for item in self._items.values():
            if item["deadline_id"] == deadline_id:
                self._emitted.add((item["user_id"], item["key_hash"], item["kind"], item["due_on"]))
                return True
        return False
