"""Host entry points for the offline Deadlines checkpoint.

The host must authenticate callers and keep web_only tools out of MCP/model access.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


_ROOT = Path(__file__).resolve().parent
_ledger = None
_deadlines = None


def _load(name):
    spec = spec_from_file_location("deadlines_" + name, _ROOT / (name + ".py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _store():
    global _ledger
    if _ledger is None:
        _ledger = _load("ledger").Ledger()
    return _ledger


def _book():
    global _deadlines
    if _deadlines is None:
        _deadlines = _load("playbook").DeadlineBook()
    return _deadlines


def verify_summons(report, inputs):
    return _load("verification").verify_summons(report, inputs)


def propose_action(user_id, **kwargs):
    return _store().propose_action(user_id, **kwargs)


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
    return _store().pause_autonomy(user_id, paused)


def undo(action_id, *, user_id):
    return _store().undo(action_id, user_id=user_id)


def run_playbook(playbook_id, trigger, *, user_id, goal_id=None, now=None, dry_run=False):
    return _book().run_playbook(playbook_id, trigger, user_id=user_id, goal_id=goal_id,
                                now=now, dry_run=dry_run)


def deadlines_for(user_id, *, keys=None, horizon_days=90, now=None):
    return _book().deadlines_for(user_id, keys=keys, horizon_days=horizon_days, now=now)
