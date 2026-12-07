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


def handle_verified_summons(report, verification, *, user_id, calendar_id, now=None):
    """Internal host hook for a report. Caller must pass the harness result.

    Dates and reminder timing are computed in plain code. This function is not
    exposed as a model tool; caller must authenticate and consent-check user.
    """
    if (not isinstance(report, dict) or report.get('kind') != 'summons'
            or report.get('state') != 'verified' or not report.get('report_id') or not user_id):
        raise ValueError('verified summons report and authenticated user required')
    if (not isinstance(verification, dict) or verification.get('report_id') != report.get('report_id')
            or verification.get('result') != 'verified' or verification.get('official_status') != 'agrees'
            or not verification.get('verification_id')
            or verification.get('check_id') != 'deadlines.summons@0.1.0'
            or not isinstance(verification.get('sources'), list)
            or any(not isinstance(source, dict) for source in verification['sources'])
            or not any(source.get('dataset_id') == 'jz4z-kudi'
                       and source.get('row_ref') and source.get('as_of')
                       for source in verification.get('sources', []) if isinstance(source, dict))):
        raise ValueError('verified OATH evidence for this report required')
    if not isinstance(calendar_id, str) or not calendar_id.strip():
        raise ValueError('app calendar selection required')
    claim = report.get('claim', {})
    if claim.get('field') != 'hearing_date':
        raise ValueError('verified hearing date claim required')
    subject = report.get('subject_key', {})
    import re
    if (not isinstance(subject, dict) or subject.get('type') != 'summons_number'
            or not isinstance(subject.get('value'), str)
            or not re.fullmatch(r'hmac-sha256:[0-9a-f]{64}', subject['value'])):
        raise ValueError('keyed summons subject required')
    from datetime import date, datetime, timedelta
    from zoneinfo import ZoneInfo
    current = datetime.fromisoformat(now.replace('Z', '+00:00')) if now else datetime.now(ZoneInfo('America/New_York'))
    if current.tzinfo is None:
        raise ValueError('now must be timezone-aware')
    current_utc = current.astimezone(ZoneInfo('UTC'))
    import re
    for source in verification['sources']:
        if source.get('dataset_id') != 'jz4z-kudi':
            continue
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', source['row_ref']):
            raise ValueError('invalid OATH row reference')
        observed = datetime.fromisoformat(source['as_of'].replace('Z', '+00:00'))
        if observed.tzinfo is None or not timedelta(0) <= current_utc - observed.astimezone(ZoneInfo('UTC')) <= timedelta(days=2):
            raise ValueError('OATH verification source must be fresh and timezone-aware')
    hearing = date.fromisoformat(claim['value'])
    if hasattr(_store(), 'record_deadline'):
        oath = next(source for source in verification['sources'] if source['dataset_id'] == 'jz4z-kudi')
        from uuid import uuid5, NAMESPACE_URL
        local_today = current.astimezone(ZoneInfo('America/New_York')).date()
        deadline_id = str(uuid5(NAMESPACE_URL, f"{user_id}:{subject['value']}:oath_hearing:{hearing.isoformat()}:{verification['verification_id']}"))
        _store().record_deadline({
            'deadline_id': deadline_id, 'user_id': user_id, 'key_type': 'summons_number',
            'key_hash': subject['value'], 'kind': 'oath_hearing', 'due_on': hearing.isoformat(),
            'source_fact': {'dataset_id': 'jz4z-kudi', 'row_ref': oath['row_ref'], 'as_of': oath['as_of']},
            'cite': 'https://data.cityofnewyork.us/d/jz4z-kudi', 'confidence': 'high',
            'status': 'passed' if hearing < local_today else 'due' if hearing == local_today else 'upcoming',
            'playbook_id': 'oath-never-default', 'run_id': verification['verification_id'],
        })
    reminder = datetime.combine(hearing - timedelta(days=1), datetime.min.time(), tzinfo=ZoneInfo('America/New_York')).replace(hour=9)
    if reminder <= current:
        reminder = datetime.combine(hearing, datetime.min.time(), tzinfo=ZoneInfo('America/New_York')).replace(hour=9)
    if reminder <= current:
        return {'status': 'no_future_reminder', 'action': None}
    action = _store().propose_action(
        user_id, type='hearing_reminder', tier='A',
        payload={'calendar_id': calendar_id, 'starts_at': reminder.isoformat(),
                 'report_id': report['report_id'], 'verification_id': verification['verification_id'],
                 'hearing_date': hearing.isoformat()},
        preview=f'Add a reminder for your OATH hearing on {hearing.isoformat()}.',
        proposed_by='module',
    )
    return {'status': action['status'],
            'action': action}


def deadlines_for(user_id, *, keys=None, horizon_days=90, now=None):
    store = _store()
    if hasattr(store, 'deadlines_for'):
        return store.deadlines_for(user_id, keys=keys, horizon_days=90 if horizon_days is None else horizon_days, now=now)
    return _book().deadlines_for(user_id, keys=keys, horizon_days=horizon_days, now=now)


def due_events(*, now=None, lead_days=7):
    """Internal scheduler hook; host publishes returned items as deadline.due."""
    store = _store()
    if hasattr(store, 'emit_due_deadlines'):
        store.emit_due_deadlines(now=now, lead_days=lead_days)
        return [event['payload'] for event in store.pending_events()
                if event['topic'] == 'deadline.due']
    return _book().due_events(now=now, lead_days=lead_days)


def ack_due(deadline_id):
    """Internal bus hook; acknowledge only after publication succeeds."""
    store = _store()
    if hasattr(store, 'ack_due'):
        return store.ack_due(deadline_id)
    return _book().ack_due(deadline_id)


def expire_ledger_items():
    """Host scheduler hook; persistent mode emits expiry events to the outbox."""
    store = _store()
    if not hasattr(store, "expire_due"):
        return {"expired_actions": 0, "expired_grants": 0}
    return store.expire_due()


jobs = [{"name": "expire-ledger-items", "every": "1m", "run": expire_ledger_items}]


def publish_due_deadlines():
    """Enqueue dated hearing reminders for the shared event publisher."""
    store = _store()
    if not hasattr(store, 'emit_due_deadlines'):
        return 0
    return store.emit_due_deadlines()


jobs.append({"name": "publish-due-deadlines", "every": "5m", "run": publish_due_deadlines})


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
