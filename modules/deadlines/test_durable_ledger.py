import tempfile
import unittest
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from durable_ledger import DurableLedger


class DurableLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.temp.name) / 'ledger.sqlite')
        self.now = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
        self.clock = lambda: self.now

    def tearDown(self):
        self.temp.cleanup()

    def proposal(self, ledger):
        return ledger.propose_action('u1', type='hearing_reminder', tier='A',
            payload={'calendar_id': 'default', 'starts_at': (self.now + timedelta(days=1)).isoformat()},
            preview='Add a hearing reminder')

    def test_approval_persists_calendar_event_and_undo(self):
        ledger = DurableLedger(self.path, self.clock)
        action = self.proposal(ledger)
        done = ledger.decide(action['action_id'], 'approve', plan_hash=action['plan_hash'], user_id='u1')
        self.assertFalse(done['receipt']['simulated'])
        restarted = DurableLedger(self.path, self.clock)
        self.assertEqual(len(restarted.calendar_events('u1')), 1)
        undone = restarted.undo(action['action_id'], user_id='u1')
        self.assertEqual(undone['status'], 'executed')
        self.assertEqual(undone['undo_of'], action['action_id'])
        self.assertEqual(undone['type'], 'undo_hearing_reminder')
        self.assertEqual(restarted.calendar_events('u1'), [])
        statuses = [event['topic'] for event in restarted.pending_events()]
        self.assertEqual(statuses.count('action.undone'), 1)
        self.assertEqual(statuses.count('action.executed'), 2)

    def test_rejection_and_expiry_persist(self):
        ledger = DurableLedger(self.path, self.clock)
        action = self.proposal(ledger)
        ledger.decide(action['action_id'], 'reject', plan_hash=action['plan_hash'], user_id='u1')
        self.assertEqual(DurableLedger(self.path, self.clock)._call('list_pending_approvals', 'u1'), [])

    def test_other_users_cannot_read_calendar(self):
        action = self.proposal(DurableLedger(self.path, self.clock))
        DurableLedger(self.path, self.clock).decide(action['action_id'], 'approve', plan_hash=action['plan_hash'], user_id='u1')
        self.assertEqual(DurableLedger(self.path, self.clock).calendar_events('u2'), [])

    def test_timezone_and_future_required(self):
        ledger = DurableLedger(self.path, self.clock)
        for starts in ['2026-12-08T12:00:00', self.now.isoformat()]:
            with self.subTest(starts=starts), self.assertRaises(ValueError):
                ledger.propose_action('u1', type='hearing_reminder', tier='A',
                    payload={'calendar_id': 'default', 'starts_at': starts}, preview='reminder')

    def test_retire_deadline_removes_unpublished_due_event(self):
        ledger = DurableLedger(self.path, self.clock)
        key = 'hmac-sha256:' + 'a' * 64
        other_key = 'hmac-sha256:' + 'b' * 64
        retained_key = 'hmac-sha256:' + 'c' * 64
        def record(deadline_id, user_id, key_hash):
            ledger.record_deadline({
                'deadline_id': deadline_id, 'user_id': user_id, 'key_hash': key_hash,
                'key_type': 'summons_number', 'kind': 'oath_reopen_request',
                'due_on': '2026-12-08', 'source_fact': {'dataset_id': 'jz4z-kudi'},
                'cite': 'https://www.nyc.gov/site/oath/hearings/missed-hearings-default-frequently-asked-questions.page',
                'playbook_id': 'oath-never-default', 'run_id': 'verification-1',
            })
        record('reopen-1', 'u1', key)
        record('reopen-2', 'u2', key)
        record('reopen-3', 'u1', other_key)
        record('reopen-4', 'u1', retained_key)
        self.assertEqual(ledger.emit_due_deadlines(now=self.now.isoformat(), lead_days=7), 4)
        self.assertTrue(ledger.ack_event('deadline:reopen-1'))
        self.assertTrue(ledger.retire_deadline('u1', key, 'oath_reopen_request'))
        self.assertFalse(ledger.retire_deadline('u1', key, 'oath_reopen_request'))
        self.assertTrue(ledger.retire_deadline('u1', other_key, 'oath_reopen_request'))
        self.assertEqual({item['key_hash'] for item in ledger.deadlines_for('u1')}, {retained_key})
        self.assertEqual({event['event_id'] for event in ledger.pending_events()},
                         {'deadline:reopen-2', 'deadline:reopen-4'})
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT delivered FROM ledger_outbox WHERE event_id=?',
                                        ('deadline:reopen-1',)).fetchone()[0], 1)
            self.assertIsNone(db.execute('SELECT delivered FROM ledger_outbox WHERE event_id=?',
                                         ('deadline:reopen-3',)).fetchone())

    def test_outbox_commits_with_decision_and_replays_until_ack(self):
        ledger = DurableLedger(self.path, self.clock)
        action = self.proposal(ledger)
        ledger.decide(action['action_id'], 'approve', plan_hash=action['plan_hash'], user_id='u1')
        events = DurableLedger(self.path, self.clock).pending_events()
        self.assertEqual([e['topic'] for e in events], ['action.proposed', 'action.executed'])
        self.assertFalse(ledger.ack_event('missing'))
        self.assertTrue(ledger.ack_event(events[0]['event_id']))
        self.assertEqual([e['topic'] for e in ledger.pending_events()], ['action.executed'])
        self.assertTrue(ledger.ack_event(events[1]['event_id']))
        self.assertEqual(ledger.pending_events(), [])

    def test_grant_events_and_changes_are_durable(self):
        ledger = DurableLedger(self.path, self.clock)
        grant = ledger.create_grant('u1', 'hearing_reminder', {'kind': 'calendar', 'id': 'default'},
                                    {'max_per_day': 3}, (self.now + timedelta(days=5)).isoformat())
        self.assertEqual(ledger.pending_events()[0]['payload']['change'], 'created')
        ledger.revoke_grant(grant['grant_id'], user_id='u1')
        self.assertEqual([e['payload']['change'] for e in ledger.pending_events()], ['created', 'revoked'])

    def test_unsupported_grant_limits_fail_closed(self):
        with self.assertRaises(ValueError):
            DurableLedger(self.path, self.clock).create_grant('u1', 'hearing_reminder',
                {'kind': 'calendar', 'id': 'default'}, {'max_per_day': 3, 'max_distance_km': 0},
                (self.now + timedelta(days=5)).isoformat())

    def test_expiry_scheduler_persists_action_and_grant_events(self):
        ledger = DurableLedger(self.path, self.clock)
        action = ledger.propose_action('u1', type='hearing_reminder', tier='A',
            payload={'calendar_id': 'default', 'starts_at': (self.now + timedelta(days=1)).isoformat()},
            preview='Reminder', ttl_seconds=60)
        grant = ledger.create_grant('u1', 'hearing_reminder', {'kind': 'calendar', 'id': 'default'},
                                    {'max_per_day': 3}, (self.now + timedelta(seconds=60)).isoformat())
        self.now += timedelta(seconds=61)
        restarted = DurableLedger(self.path, self.clock)
        outcome = restarted.expire_due()
        self.assertEqual(outcome, {'expired_actions': 1, 'expired_grants': 1})
        self.assertEqual([event['topic'] for event in restarted.pending_events()],
                         ['action.proposed', 'grant.changed', 'action.expired', 'grant.changed'])
        self.assertEqual(restarted.pending_events()[-1]['payload']['change'], 'expired')
        self.assertEqual(restarted.expire_due(), {'expired_actions': 0, 'expired_grants': 0})

    def test_expiry_boundary_repeat_and_revoked_grant(self):
        ledger = DurableLedger(self.path, self.clock)
        action = ledger.propose_action('u1', type='hearing_reminder', tier='A',
            payload={'calendar_id': 'default', 'starts_at': (self.now + timedelta(days=1)).isoformat()},
            preview='Reminder', ttl_seconds=60)
        grant = ledger.create_grant('u1', 'hearing_reminder', {'kind': 'calendar', 'id': 'default'},
                                    {'max_per_day': 3}, (self.now + timedelta(seconds=60)).isoformat())
        self.now += timedelta(seconds=60)
        self.assertEqual(ledger.expire_due(), {'expired_actions': 1, 'expired_grants': 1})
        count = len(ledger.pending_events())
        self.assertEqual(ledger.expire_due(), {'expired_actions': 0, 'expired_grants': 0})
        self.assertEqual(len(DurableLedger(self.path, self.clock).pending_events()), count)
        self.assertEqual([event['topic'] for event in ledger.pending_events()].count('action.expired'), 1)

    def test_user_pause_and_resume_events_ignore_inactive_grants(self):
        ledger = DurableLedger(self.path, self.clock)
        active = ledger.create_grant('u1', 'hearing_reminder', {'kind': 'calendar', 'id': 'default'},
                                     {'max_per_day': 3}, (self.now + timedelta(days=3)).isoformat())
        paused = ledger.create_grant('u1', 'hearing_reminder', {'kind': 'goal', 'id': 'g1'},
                                     {'max_per_day': 3}, (self.now + timedelta(days=3)).isoformat())
        ledger._call('pause_autonomy', 'u1', True)
        ledger._call('pause_autonomy', 'u1', False)
        changes = [e['payload']['change'] for e in ledger.pending_events() if e['topic'] == 'grant.changed']
        self.assertEqual(changes, ['created', 'created', 'paused', 'paused', 'resumed', 'resumed'])

    def test_undo_retry_returns_same_action_without_duplicate_event(self):
        ledger = DurableLedger(self.path, self.clock)
        action = self.proposal(ledger)
        ledger.decide(action['action_id'], 'approve', plan_hash=action['plan_hash'], user_id='u1')
        first = ledger.undo(action['action_id'], user_id='u1')
        restarted = DurableLedger(self.path, self.clock)
        retry = restarted.undo(action['action_id'], user_id='u1')
        self.assertEqual(retry['action_id'], first['action_id'])
        topics = [event['topic'] for event in restarted.pending_events()]
        self.assertEqual(topics.count('action.undone'), 1)
        self.assertEqual(topics.count('action.executed'), 2)
        with self.assertRaises(ValueError):
            restarted.undo(first['action_id'], user_id='u1')
        topics_after_retry = [event['topic'] for event in restarted.pending_events()]
        self.assertEqual(topics_after_retry.count('action.undone'), 1)

    def test_verified_reminder_proposal_deduplicates_atomically(self):
        ledger = DurableLedger(self.path, self.clock)
        kwargs = dict(type='hearing_reminder', tier='A',
            payload={'calendar_id': 'default', 'starts_at': (self.now + timedelta(days=1)).isoformat(),
                     'verification_id': 'verification-1'}, preview='Reminder', proposed_by='module')
        first = ledger.propose_action('u1', **kwargs)
        retry = DurableLedger(self.path, self.clock).propose_action('u1', **kwargs)
        self.assertEqual(retry['action_id'], first['action_id'])
        self.assertEqual(sum(e['topic'] == 'action.proposed' for e in ledger.pending_events()), 1)

    def test_deadline_persists_and_emits_once_to_outbox(self):
        ledger = DurableLedger(self.path, self.clock)
        deadline = {'deadline_id': 'd1', 'user_id': 'u1', 'key_hash': 'hmac-sha256:' + 'a' * 64,
                    'kind': 'oath_hearing', 'due_on': '2026-12-10', 'source_fact': {'dataset_id': 'jz4z-kudi'},
                    'cite': 'https://data.cityofnewyork.us/d/jz4z-kudi', 'playbook_id': 'oath-never-default',
                    'run_id': 'v1', 'confidence': 'high', 'status': 'upcoming'}
        ledger.record_deadline(deadline)
        self.assertEqual(ledger.deadlines_for('u1')[0]['deadline_id'], 'd1')
        self.assertEqual(ledger.emit_due_deadlines(), 1)
        self.assertEqual(ledger.emit_due_deadlines(), 0)
        event = ledger.pending_events()[0]
        self.assertEqual(event['topic'], 'deadline.due')
        self.assertEqual(event['event_id'], 'deadline:d1')

    def test_rescheduled_deadline_retires_stale_pending_event(self):
        ledger = DurableLedger(self.path, self.clock)
        base = {'user_id': 'u1', 'key_hash': 'hmac-sha256:' + 'b' * 64,
                'kind': 'oath_hearing', 'source_fact': {'dataset_id': 'jz4z-kudi'},
                'cite': 'https://data.cityofnewyork.us/d/jz4z-kudi', 'playbook_id': 'oath-never-default', 'run_id': 'v1'}
        ledger.record_deadline(dict(base, deadline_id='old', due_on='2026-12-10'))
        ledger.emit_due_deadlines()
        self.assertEqual(ledger.pending_events()[0]['event_id'], 'deadline:old')
        ledger.record_deadline(dict(base, deadline_id='new', due_on='2026-12-11', run_id='v2'))
        self.assertEqual(ledger.pending_events(), [])
        self.assertEqual(ledger.emit_due_deadlines(), 1)
        self.assertEqual(ledger.pending_events()[0]['event_id'], 'deadline:new')

    def test_older_fresh_snapshot_cannot_replace_persisted_deadline(self):
        ledger = DurableLedger(self.path, self.clock)
        base = {'user_id': 'u1', 'key_hash': 'hmac-sha256:' + '9' * 64,
                'kind': 'oath_hearing', 'source_fact': {'dataset_id': 'jz4z-kudi'},
                'cite': 'https://data.cityofnewyork.us/d/jz4z-kudi',
                'playbook_id': 'oath-never-default', 'run_id': 'v1'}
        latest = dict(base, deadline_id='latest', due_on='2026-12-10',
                      source_fact={'dataset_id': 'jz4z-kudi', 'as_of': '2026-12-07T10:00:00+00:00'})
        ledger.record_deadline(latest)
        stale = dict(base, deadline_id='stale', due_on='2026-12-11',
                     source_fact={'dataset_id': 'jz4z-kudi', 'as_of': '2026-12-07T09:00:00+00:00'})
        with self.assertRaisesRegex(ValueError, 'older OATH evidence'):
            ledger.record_deadline(stale)
        undated = dict(base, deadline_id='undated', due_on='2026-12-12')
        with self.assertRaisesRegex(ValueError, 'undated evidence'):
            ledger.record_deadline(undated)
        self.assertEqual(ledger.deadlines_for('u1')[0]['deadline_id'], 'latest')

    def test_reverification_same_due_date_does_not_reset_emitted_event(self):
        ledger = DurableLedger(self.path, self.clock)
        common = {'user_id': 'u1', 'key_hash': 'hmac-sha256:' + 'c' * 64,
                  'kind': 'oath_hearing', 'due_on': '2026-12-10',
                  'source_fact': {'dataset_id': 'jz4z-kudi'}, 'cite': 'https://data.cityofnewyork.us/d/jz4z-kudi',
                  'playbook_id': 'oath-never-default'}
        ledger.record_deadline(dict(common, deadline_id='v1', run_id='v1'))
        self.assertEqual(ledger.emit_due_deadlines(), 1)
        self.assertTrue(ledger.ack_due('v1'))
        ledger.record_deadline(dict(common, deadline_id='v2', run_id='v2'))
        self.assertEqual(ledger.emit_due_deadlines(), 0)
        self.assertEqual(ledger.pending_events(), [])

    def test_same_date_record_returns_canonical_deadline_id(self):
        ledger = DurableLedger(self.path, self.clock)
        record = {'deadline_id': 'first', 'user_id': 'u1', 'key_hash': 'hmac-sha256:' + 'd' * 64,
                  'kind': 'oath_hearing', 'due_on': '2026-12-10', 'source_fact': {}, 'cite': 'https://data.cityofnewyork.us/d/jz4z-kudi',
                  'playbook_id': 'oath-never-default', 'run_id': 'v1'}
        self.assertEqual(ledger.record_deadline(record)['deadline_id'], 'first')
        second = dict(record, deadline_id='second', run_id='v2')
        self.assertEqual(ledger.record_deadline(second)['deadline_id'], 'first')

    def test_deadline_status_advances_with_clock(self):
        ledger = DurableLedger(self.path, self.clock)
        ledger.record_deadline({'deadline_id': 'd', 'user_id': 'u1', 'key_hash': 'hmac-sha256:' + 'e' * 64,
            'kind': 'oath_hearing', 'due_on': '2026-12-08', 'source_fact': {},
            'cite': 'https://data.cityofnewyork.us/d/jz4z-kudi', 'playbook_id': 'oath-never-default', 'run_id': 'v'})
        self.assertEqual(ledger.deadlines_for('u1')[0]['status'], 'upcoming')
        self.now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
        self.assertEqual(ledger.deadlines_for('u1')[0]['status'], 'due')

    def test_due_event_status_is_recomputed_at_emit_time(self):
        ledger = DurableLedger(self.path, self.clock)
        deadline = {'deadline_id': 'd-today', 'user_id': 'u1', 'key_hash': 'hmac-sha256:' + 'f' * 64,
                    'kind': 'oath_hearing', 'due_on': '2026-12-08', 'source_fact': {},
                    'cite': 'https://data.cityofnewyork.us/d/jz4z-kudi', 'playbook_id': 'oath-never-default', 'run_id': 'v'}
        ledger.record_deadline(deadline)
        self.assertEqual(ledger.emit_due_deadlines(lead_days=0), 0)
        self.now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
        self.assertEqual(ledger.emit_due_deadlines(lead_days=0), 1)
        self.assertEqual(ledger.pending_events()[0]['payload']['status'], 'due')

    def test_deadlines_for_keeps_recent_passed_status_visible(self):
        ledger = DurableLedger(self.path, self.clock)
        ledger.record_deadline({'deadline_id': 'd-past', 'user_id': 'u1', 'key_hash': 'hmac-sha256:' + '1' * 64,
            'kind': 'oath_hearing', 'due_on': '2026-12-05', 'source_fact': {},
            'cite': 'https://data.cityofnewyork.us/d/jz4z-kudi', 'playbook_id': 'oath-never-default', 'run_id': 'v'})
        found = ledger.deadlines_for('u1')
        self.assertEqual(found[0]['status'], 'passed')

    def test_multiple_grants_batch_expiry(self):
        ledger = DurableLedger(self.path, self.clock)
        # Create 3 grants with short TTLs
        g1 = ledger.create_grant('u1', 'hearing_reminder', {'kind': 'calendar', 'id': 'default'}, {'max_per_day': 3}, (self.now + timedelta(seconds=30)).isoformat())
        g2 = ledger.create_grant('u1', 'hearing_reminder', {'kind': 'calendar', 'id': 'default'}, {'max_per_day': 3}, (self.now + timedelta(seconds=30)).isoformat())
        g3 = ledger.create_grant('u1', 'hearing_reminder', {'kind': 'calendar', 'id': 'default'}, {'max_per_day': 3}, (self.now + timedelta(days=5)).isoformat())
        
        # Advance clock past 30 seconds but before 5 days
        self.now += timedelta(seconds=31)
        restarted = DurableLedger(self.path, self.clock)
        outcome = restarted.expire_due()
        
        # Verify exactly 2 grants expired and 1 remains active
        self.assertEqual(outcome['expired_grants'], 2)
        active_grants = restarted.list_grants('u1')
        self.assertEqual(len(active_grants), 1)
        self.assertEqual(active_grants[0]['grant_id'], g3['grant_id'])
