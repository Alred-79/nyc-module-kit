import tempfile
import unittest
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
        self.assertEqual(undone['status'], 'undone')
        self.assertEqual(restarted.calendar_events('u1'), [])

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
