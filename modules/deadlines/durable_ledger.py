"""SQLite ledger for a single service; calendar records commit with approvals.

Trusted host only: authenticate every user and enforce web-only grant/decision
entry points. Store the database in private application storage, never git.
"""
from copy import deepcopy
from datetime import datetime, timedelta
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import os
import sqlite3

_spec = spec_from_file_location('deadlines_base_ledger', Path(__file__).with_name('ledger.py'))
_base = module_from_spec(_spec)
_spec.loader.exec_module(_base)


class _CalendarLedger(_base.Ledger):
    def __init__(self, clock):
        super().__init__(clock)
        self.calendar = {}

    def _execute(self, action, decided_by):
        due = datetime.fromisoformat(action['payload']['starts_at'])
        if due <= self.clock():
            raise ValueError('reminder must start in the future')
        super()._execute(action, decided_by)
        action['undo_until'] = min(due, self.clock() + timedelta(hours=24)).isoformat()
        action['receipt']['simulated'] = False
        action['receipt']['calendar_event_id'] = action['action_id']
        self.calendar[action['action_id']] = {
            'event_id': action['action_id'], 'user_id': action['user_id'],
            'calendar_id': action['payload']['calendar_id'],
            'starts_at': due.isoformat(), 'title': 'Hearing reminder',
        }

    def undo(self, action_id, *, user_id):
        result = super().undo(action_id, user_id=user_id)
        self.calendar.pop(action_id, None)
        return result


class DurableLedger:
    """Serialized SQLite transactions provide atomic, restart-safe app actions.

    No external calendar or notifications. Suitable for small local deployment;
    JSON state is intentionally simple and must be migrated before large scale.
    """
    def __init__(self, path, clock=_base.utcnow):
        self.path = str(path)
        if self.path == ':memory:':
            raise ValueError('durable ledger requires a file')
        parent = Path(self.path).parent
        if not parent.is_dir() or parent.stat().st_mode & 0o077:
            raise PermissionError('ledger directory must exist and be private (mode 0700)')
        if Path(self.path).exists() and Path(self.path).stat().st_mode & 0o077:
            raise PermissionError('ledger database must be private (mode 0600)')
        previous_umask = os.umask(0o077)
        try:
            Path(self.path).touch(mode=0o600, exist_ok=True)
            os.chmod(self.path, 0o600)
        finally:
            os.umask(previous_umask)
        self.clock = clock
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS ledger_state (id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL)')

    def _call(self, method, *args, **kwargs):
        db = sqlite3.connect(self.path, timeout=30)
        try:
            db.execute('BEGIN IMMEDIATE')
            ledger = _CalendarLedger(self.clock)
            row = db.execute('SELECT body FROM ledger_state WHERE id=1').fetchone()
            if row:
                state = json.loads(row[0])
                ledger._actions = state['actions']
                ledger._grants = state['grants']
                ledger._paused_users = set(state['paused_users'])
                ledger.autonomy_enabled = state['autonomy_enabled']
                ledger.calendar = state['calendar']
            if method == 'calendar_events':
                result = deepcopy([event for event in ledger.calendar.values() if event['user_id'] == args[0]])
            elif method == 'set_autonomy_enabled':
                ledger.autonomy_enabled = args[0]
                result = {'enabled': args[0]}
            else:
                result = getattr(ledger, method)(*args, **kwargs)
            state = dict(actions=ledger._actions, grants=ledger._grants,
                         paused_users=sorted(ledger._paused_users),
                         autonomy_enabled=ledger.autonomy_enabled, calendar=ledger.calendar)
            db.execute('INSERT OR REPLACE INTO ledger_state VALUES (1, ?)',
                       (json.dumps(state, allow_nan=False),))
            db.commit()
            return result
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def propose_action(self, user_id, **kwargs):
        payload = kwargs.get('payload')
        if not isinstance(payload, dict) or not isinstance(payload.get('calendar_id'), str) or not payload['calendar_id'].strip():
            raise ValueError('calendar_id required')
        try:
            starts_at = datetime.fromisoformat(payload['starts_at'])
            if starts_at.tzinfo is None or starts_at <= self.clock():
                raise ValueError('future timezone-aware starts_at required')
        except (KeyError, TypeError):
            raise ValueError('future timezone-aware starts_at required') from None
        return self._call('propose_action', user_id, **kwargs)

    def decide(self, *args, **kwargs):
        return self._call('decide', *args, **kwargs)

    def undo(self, *args, **kwargs):
        return self._call('undo', *args, **kwargs)

    def create_grant(self, *args, **kwargs):
        limits = args[3] if len(args) > 3 else kwargs.get('limits')
        if not isinstance(limits, dict) or set(limits) != {'max_per_day'}:
            raise ValueError('only max_per_day grant limit is supported')
        return self._call('create_grant', *args, **kwargs)

    def revoke_grant(self, *args, **kwargs):
        return self._call('revoke_grant', *args, **kwargs)

    def list_grants(self, user_id):
        return self._call('list_grants', user_id)

    def list_pending_approvals(self, user_id):
        return self._call('list_pending_approvals', user_id)

    def pause_autonomy(self, user_id, paused=True):
        if not isinstance(paused, bool):
            raise ValueError('paused must be boolean')
        return self._call('pause_autonomy', user_id, paused)

    def set_autonomy_enabled(self, enabled):
        """Trusted host kill switch; do not expose to models."""
        if not isinstance(enabled, bool):
            raise ValueError('enabled must be boolean')
        return self._call('set_autonomy_enabled', enabled)

    def calendar_events(self, user_id):
        return self._call('calendar_events', user_id)
