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
from contextlib import closing
from uuid import uuid4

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
        original = self._actions[action_id]
        if original['user_id'] != user_id:
            raise PermissionError('action belongs to another user')
        if original['type'] == 'undo_hearing_reminder':
            raise ValueError('undo actions cannot themselves be undone')
        if original['status'] == 'undone':
            prior = next((action for action in self._actions.values()
                          if action.get('undo_of') == action_id), None)
            if prior is None:
                raise RuntimeError('undone action is missing its undo record')
            return deepcopy(prior)
        super().undo(action_id, user_id=user_id)
        self.calendar.pop(action_id, None)
        undo_id = str(uuid4())
        undo = dict(action_id=undo_id, user_id=user_id, goal_id=original.get('goal_id'),
                    plan_id=original.get('plan_id'), type='undo_hearing_reminder', tier='A',
                    payload={'calendar_id': original['payload']['calendar_id'],
                             'removed_event_id': action_id},
                    preview='Remove the hearing reminder from the app calendar',
                    ttl=original['undo_until'], undo_of=action_id, status='executed',
                    approved_at=self.clock().isoformat(), decided_by='person',
                    receipt={'id': undo_id, 'removed_event_id': action_id,
                             'executed_at': self.clock().isoformat(), 'simulated': False})
        undo['plan_hash'] = _base.Ledger._hash(undo)
        self._actions[undo_id] = undo
        return deepcopy(undo)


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
        with closing(sqlite3.connect(self.path)) as db:
            db.execute('CREATE TABLE IF NOT EXISTS ledger_state (id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS ledger_outbox (event_id TEXT PRIMARY KEY, topic TEXT NOT NULL, payload TEXT NOT NULL, delivered INTEGER NOT NULL DEFAULT 0)')
            db.execute('CREATE TABLE IF NOT EXISTS deadlines (deadline_id TEXT PRIMARY KEY, user_id TEXT NOT NULL, key_hash TEXT NOT NULL, kind TEXT NOT NULL, due_on TEXT NOT NULL, body TEXT NOT NULL, emitted INTEGER NOT NULL DEFAULT 0, UNIQUE(user_id, key_hash, kind))')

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
            old_actions = deepcopy(ledger._actions)
            old_grants = deepcopy(ledger._grants)
            old_paused = set(ledger._paused_users)
            if method == 'propose_action' and isinstance(kwargs.get('payload'), dict) and kwargs['payload'].get('verification_id'):
                match = next((a for a in ledger._actions.values()
                              if a['user_id'] == args[0] and a['type'] == kwargs.get('type')
                              and a.get('payload', {}).get('verification_id') == kwargs['payload']['verification_id']
                              and a.get('payload', {}).get('calendar_id') == kwargs['payload'].get('calendar_id')), None)
                if match:
                    result = deepcopy(match)
                else:
                    result = getattr(ledger, method)(*args, **kwargs)
            elif method == 'calendar_events':
                result = deepcopy([event for event in ledger.calendar.values() if event['user_id'] == args[0]])
            elif method == 'set_autonomy_enabled':
                ledger.autonomy_enabled = args[0]
                result = {'enabled': args[0]}
            elif method == 'expire_due':
                expired_actions = 0
                for action in ledger._actions.values():
                    was_pending = action['status'] == 'proposed'
                    ledger._expire(action)
                    expired_actions += was_pending and action['status'] == 'expired'
                result = {'expired_actions': expired_actions, 'expired_grants': 0}
            else:
                result = getattr(ledger, method)(*args, **kwargs)
            if method == 'expire_due':
                expired_grants = 0
                for grant in ledger._grants.values():
                    if not grant.get('revoked_at') and not grant.get('expired_at') and datetime.fromisoformat(grant['expires_at']) <= self.clock():
                        grant['expired_at'] = self.clock().isoformat()
                        expired_grants += 1
                result['expired_grants'] = expired_grants
            events = []
            for action_id, action in ledger._actions.items():
                old = old_actions.get(action_id)
                if old is None or old.get('status') != action.get('status'):
                    events.append(('action.' + action['status'], action))
            for grant_id, grant in ledger._grants.items():
                old = old_grants.get(grant_id)
                if old is None:
                    change = 'created'
                elif old.get('revoked_at') != grant.get('revoked_at'):
                    change = 'revoked'
                elif old.get('paused_at') != grant.get('paused_at'):
                    change = 'paused'
                elif old.get('expired_at') != grant.get('expired_at'):
                    change = 'expired'
                elif old.get('uses') != grant.get('uses'):
                    continue
                else:
                    continue
                events.append(('grant.changed', {'grant_id': grant_id, 'user_id': grant['user_id'],
                              'action_type': grant['action_type'], 'change': change}))
            if method == 'pause_autonomy':
                user_id = args[0]
                paused_now = user_id in ledger._paused_users
                if paused_now != (user_id in old_paused):
                    for grant in ledger._grants.values():
                        if (grant['user_id'] == user_id and not grant.get('revoked_at')
                                and not grant.get('expired_at') and not grant.get('paused_at')
                                and datetime.fromisoformat(grant['expires_at']) > self.clock()):
                            events.append(('grant.changed', {'grant_id': grant['grant_id'], 'user_id': user_id,
                                          'action_type': grant['action_type'],
                                          'change': 'paused' if paused_now else 'resumed'}))
            state = dict(actions=ledger._actions, grants=ledger._grants,
                         paused_users=sorted(ledger._paused_users),
                         autonomy_enabled=ledger.autonomy_enabled, calendar=ledger.calendar)
            db.execute('INSERT OR REPLACE INTO ledger_state VALUES (1, ?)',
                       (json.dumps(state, allow_nan=False),))
            for topic, payload in events:
                db.execute('INSERT INTO ledger_outbox(event_id, topic, payload) VALUES (?, ?, ?)',
                           (str(uuid4()), topic, json.dumps(payload, allow_nan=False)))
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

    def expire_due(self):
        """Scheduler hook: expire unanswered actions and grants, enqueue events."""
        return self._call('expire_due')

    def pending_events(self, limit=100):
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError('limit must be 1..1000')
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute('SELECT event_id, topic, payload FROM ledger_outbox WHERE delivered=0 ORDER BY rowid LIMIT ?', (limit,)).fetchall()
        return [{'event_id': eid, 'topic': topic, 'payload': json.loads(payload)} for eid, topic, payload in rows]

    def pending_event_count(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute('SELECT COUNT(*) FROM ledger_outbox WHERE delivered=0').fetchone()[0]

    def record_deadline(self, deadline):
        required = {'deadline_id', 'user_id', 'key_hash', 'kind', 'due_on', 'source_fact', 'cite', 'playbook_id', 'run_id'}
        if not isinstance(deadline, dict) or not required.issubset(deadline):
            raise ValueError('complete deadline record required')
        import re
        from datetime import date
        if not re.fullmatch(r'hmac-sha256:[0-9a-f]{64}', deadline['key_hash']):
            raise ValueError('keyed summons hash required')
        date.fromisoformat(deadline['due_on'])
        with closing(sqlite3.connect(self.path)) as db:
            db.execute('BEGIN IMMEDIATE')
            previous = db.execute('SELECT deadline_id,due_on,emitted,body FROM deadlines WHERE user_id=? AND key_hash=? AND kind=?',
                                  (deadline['user_id'], deadline['key_hash'], deadline['kind'])).fetchone()
            event_id = deadline['deadline_id']
            emitted = 0
            if previous:
                old_body = json.loads(previous[3])
                old_as_of = old_body.get('source_fact', {}).get('as_of')
                new_as_of = deadline.get('source_fact', {}).get('as_of')
                if old_as_of:
                    if not isinstance(new_as_of, str) or not new_as_of:
                        raise ValueError('dated deadline state cannot be replaced by undated evidence')
                    from datetime import datetime
                    if not isinstance(old_as_of, str):
                        raise ValueError('stored OATH source timestamp is invalid')
                    try:
                        old_time = datetime.fromisoformat(old_as_of.replace('Z', '+00:00'))
                        new_time = datetime.fromisoformat(new_as_of.replace('Z', '+00:00'))
                    except ValueError as error:
                        raise ValueError('OATH source timestamps are invalid') from error
                    if old_time.tzinfo is None or new_time.tzinfo is None:
                        raise ValueError('OATH source timestamps must be timezone-aware')
                    if new_time < old_time:
                        raise ValueError('older OATH evidence cannot replace newer deadline state')
            if previous and previous[1] == deadline['due_on']:
                event_id, emitted = previous[0], previous[2]
            elif previous:
                db.execute('DELETE FROM ledger_outbox WHERE event_id=? AND delivered=0', ('deadline:' + previous[0],))
            stored = dict(deadline, deadline_id=event_id)
            from zoneinfo import ZoneInfo
            today = self.clock().astimezone(ZoneInfo('America/New_York')).date()
            due = date.fromisoformat(stored['due_on'])
            stored['status'] = 'passed' if due < today else 'due' if due == today else 'upcoming'
            db.execute('INSERT INTO deadlines(deadline_id,user_id,key_hash,kind,due_on,body,emitted) VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id,key_hash,kind) DO UPDATE SET deadline_id=excluded.deadline_id,due_on=excluded.due_on,body=excluded.body,emitted=excluded.emitted',
                       (event_id, deadline['user_id'], deadline['key_hash'], deadline['kind'], deadline['due_on'], json.dumps(stored), emitted))
            db.commit()
        return deepcopy(stored)

    def retire_deadline(self, user_id, key_hash, kind):
        """Remove an obsolete deadline and its not-yet-delivered due event."""
        import re
        if not user_id or not isinstance(key_hash, str) or not re.fullmatch(r'hmac-sha256:[0-9a-f]{64}', key_hash):
            raise ValueError('authenticated user and keyed summons hash required')
        if kind not in {'oath_hearing', 'oath_reopen_request'}:
            raise ValueError('unsupported deadline kind')
        with closing(sqlite3.connect(self.path, timeout=30)) as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT deadline_id FROM deadlines WHERE user_id=? AND key_hash=? AND kind=?',
                             (user_id, key_hash, kind)).fetchone()
            if row is None:
                db.commit()
                return False
            db.execute('DELETE FROM ledger_outbox WHERE event_id=? AND delivered=0', ('deadline:' + row[0],))
            db.execute('DELETE FROM deadlines WHERE user_id=? AND key_hash=? AND kind=?',
                       (user_id, key_hash, kind))
            db.commit()
        return True

    def deadlines_for(self, user_id, *, keys=None, horizon_days=90, now=None):
        from datetime import date, datetime, timedelta
        from zoneinfo import ZoneInfo
        if isinstance(horizon_days, bool) or not isinstance(horizon_days, int) or horizon_days < 0:
            raise ValueError('invalid horizon')
        current = datetime.fromisoformat(now.replace('Z', '+00:00')) if now else self.clock()
        if current.tzinfo is None:
            raise ValueError('now must be timezone-aware')
        today = current.astimezone(ZoneInfo('America/New_York')).date()
        start = today - timedelta(days=30)
        end = today + timedelta(days=horizon_days)
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute('SELECT body FROM deadlines WHERE user_id=? AND due_on BETWEEN ? AND ? ORDER BY due_on', (user_id, start.isoformat(), end.isoformat())).fetchall()
        items = [json.loads(row[0]) for row in rows]
        for item in items:
            due = date.fromisoformat(item['due_on'])
            item['status'] = 'passed' if due < today else 'due' if due == today else 'upcoming'
        allowed = set(keys) if keys is not None else None
        return [item for item in items if allowed is None or item['key_hash'] in allowed]

    def emit_due_deadlines(self, *, now=None, lead_days=7):
        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo
        if isinstance(lead_days, bool) or not isinstance(lead_days, int) or not 0 <= lead_days <= 90:
            raise ValueError('lead_days must be 0..90')
        current = datetime.fromisoformat(now.replace('Z', '+00:00')) if now else self.clock()
        if current.tzinfo is None:
            raise ValueError('now must be timezone-aware')
        today = current.astimezone(ZoneInfo('America/New_York')).date()
        through = today + timedelta(days=lead_days)
        with closing(sqlite3.connect(self.path, timeout=30)) as db:
            db.execute('BEGIN IMMEDIATE')
            rows = db.execute('SELECT deadline_id,body FROM deadlines WHERE emitted=0 AND due_on BETWEEN ? AND ?', (today.isoformat(), through.isoformat())).fetchall()
            for deadline_id, body in rows:
                payload = json.loads(body)
                due = datetime.fromisoformat(payload['due_on']).date()
                payload['status'] = 'passed' if due < today else 'due' if due == today else 'upcoming'
                event_id = 'deadline:' + deadline_id
                db.execute('INSERT OR IGNORE INTO ledger_outbox(event_id,topic,payload,delivered) VALUES(?,?,?,0)',
                           (event_id, 'deadline.due', json.dumps(payload)))
                db.execute('UPDATE deadlines SET emitted=1 WHERE deadline_id=?', (deadline_id,))
            db.commit()
        return len(rows)

    def ack_due(self, deadline_id):
        return self.ack_event('deadline:' + deadline_id)

    def ack_event(self, event_id):
        with closing(sqlite3.connect(self.path)) as db:
            result = db.execute('UPDATE ledger_outbox SET delivered=1 WHERE event_id=? AND delivered=0', (event_id,))
            db.commit()
            return result.rowcount == 1
