"""Host entry points for the offline Deadlines checkpoint.

The host must authenticate callers and keep web_only tools out of MCP/model access.
"""
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path


_ROOT = Path(__file__).resolve().parent
_ledger = None
_deadlines = None
_packet_pipeline = None
_event_publisher = None


def _load(name):
    spec = spec_from_file_location("deadlines_" + name, _ROOT / (name + ".py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _store():
    global _ledger
    if _ledger is None:
        path = os.environ.get("DEADLINES_LEDGER_PATH")
        _ledger = (_load("durable_ledger").DurableLedger(path)
                   if path else _load("ledger").Ledger())
    return _ledger


def _book():
    global _deadlines
    if _deadlines is None:
        _deadlines = _load("playbook").DeadlineBook()
    return _deadlines


def verify_summons(report, inputs):
    return _load("verification").verify_summons(report, inputs)


def propose_action(user_id, **kwargs):
    if "proposed_by" in kwargs:
        raise ValueError("caller cannot set action provenance")
    # The shared token endpoint cannot distinguish an outside AI from a module
    # yet. Ask for every action until the owner host stamps trusted provenance.
    return _store().propose_action(user_id, proposed_by="outside_ai", **kwargs)


def list_pending_approvals(user_id):
    return _store().list_pending_approvals(user_id)


def decide(action_id, decision, *, plan_hash, user_id, edits=None):
    return _store().decide(action_id, decision, plan_hash=plan_hash, user_id=user_id, edits=edits)


def create_grant(user_id, action_type, scope, limits, expires_at):
    return _store().create_grant(user_id, action_type, scope, limits, expires_at)


def list_grants(user_id):
    return _store().list_grants(user_id)


def revoke_grant(grant_id, *, user_id):
    return _store().revoke_grant(grant_id, user_id=user_id)


def pause_autonomy(user_id, paused=True):
    if paused is not True:
        raise ValueError("resuming autonomy requires the authenticated web shell")
    return _store().pause_autonomy(user_id, True)


def resume_autonomy(user_id):
    """Web-shell-only entry point; never expose as a token/MCP tool."""
    return _store().pause_autonomy(user_id, False)


def undo(action_id, *, user_id):
    return _store().undo(action_id, user_id=user_id)


def run_playbook(playbook_id, trigger, *, user_id, goal_id=None, now=None, dry_run=False):
    # Caller-supplied status is not proof of an OATH default. The token tool
    # previews the hearing only and never writes a deadline.
    safe_trigger = dict(trigger)
    for key in ("official_status", "prior_reopen_request", "missed_hearing_date"):
        safe_trigger.pop(key, None)
    result = _book().run_playbook(playbook_id, safe_trigger, user_id=user_id, goal_id=goal_id,
                                  now=now, dry_run=True)
    result["status"] = "unverified_preview"
    for deadline in result["deadlines"]:
        deadline["confidence"] = "possible"
        deadline["source_fact"] = {"unverified": True}
    return result


def deadlines_for(user_id, *, keys=None, horizon_days=90, now=None):
    return _book().deadlines_for(user_id, keys=keys, horizon_days=horizon_days, now=now)


def due_events(*, now=None, lead_days=7):
    """Internal scheduler hook; host publishes returned items as deadline.due."""
    return _book().due_events(now=now, lead_days=lead_days)


def ack_due(deadline_id):
    """Internal bus hook; acknowledge only after publication succeeds."""
    return _book().ack_due(deadline_id)


def expire_ledger_items():
    """Host scheduler hook; persistent mode emits expiry events to the outbox."""
    store = _store()
    if not hasattr(store, "expire_due"):
        return {"expired_actions": 0, "expired_grants": 0}
    return store.expire_due()


jobs = [{"name": "expire-ledger-items", "every": "1m", "run": expire_ledger_items}]


def install_event_publisher(publisher):
    """Trusted host startup hook; publisher(topic, payload, event_id) is idempotent."""
    global _event_publisher
    if not callable(publisher):
        raise ValueError("event publisher callback required")
    _event_publisher = publisher


def dispatch_ledger_events(limit=100):
    """Deliver durable outbox events and ack only successful publishes."""
    store = _store()
    if _event_publisher is None or not hasattr(store, "pending_events"):
        count = store.pending_event_count() if hasattr(store, "pending_event_count") else None
        return {"delivered": 0, "pending": count, "configured": False}
    delivered = 0
    for event in store.pending_events(limit=limit):
        _event_publisher(event["topic"], event["payload"], event["event_id"])
        if store.ack_event(event["event_id"]):
            delivered += 1
    pending = store.pending_event_count() if hasattr(store, "pending_event_count") else None
    return {"delivered": delivered, "pending": pending, "configured": True}


jobs.append({"name": "dispatch-ledger-events", "every": "10s", "run": dispatch_ledger_events})


def render_packet(kind, facts, *, user_id, lang="en", goal_id=None):
    # A source URL and consent marker supplied by the caller are not proof.
    # The owner must install a trusted fact resolver, an E2B job and S3 storage
    # before this token entry point can return a packet to any caller.
    if _packet_pipeline is None:
        raise RuntimeError("packet rendering requires trusted facts and E2B integration")
    return _packet_pipeline.render_packet(kind, facts, user_id=user_id, lang=lang, goal_id=goal_id)


def install_packet_pipeline(pipeline):
    """Trusted host startup only; never list this as an exposed tool."""
    global _packet_pipeline
    _packet_pipeline = pipeline
