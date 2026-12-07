import json
import unittest
from pathlib import Path

import service


class ServiceContractTests(unittest.TestCase):
    def test_manifest_entries_exist_in_service(self):
        manifest = json.loads((Path(__file__).parent / "manifest.json").read_text())
        self.assertEqual(manifest["verify_handlers"]["summons"], "verify_summons")
        self.assertTrue(callable(service.verify_summons))
        for entry in manifest["exposes"]:
            with self.subTest(function=entry["function"]):
                self.assertTrue(callable(getattr(service, entry["function"])))
        access = {item["function"]: item["access"] for item in manifest["exposes"]}
        self.assertEqual(access["decide"], "web_only")
        self.assertEqual(access["create_grant"], "web_only")
        self.assertEqual(access["resume_autonomy"], "web_only")

    def test_token_entry_points_do_not_gain_power(self):
        with self.assertRaises(ValueError):
            service.pause_autonomy("person-1", False)
        with self.assertRaises(ValueError):
            service.propose_action("person-1", type="hearing_reminder", tier="A", payload={},
                                   preview="Add", proposed_by="module")

    def test_token_playbook_ignores_unproved_default(self):
        data = {"key_hash": "hmac-sha256:" + "a" * 64, "hearing_date": "2026-12-01",
                "row_ref": "synthetic-row", "as_of": "2026-12-07T10:00:00+00:00",
                "official_status": "default", "prior_reopen_request": False,
                "missed_hearing_date": "2026-12-01"}
        result = service.run_playbook("oath-never-default", data, user_id="person-1",
                                      now="2026-12-07T12:00:00+00:00")
        self.assertEqual(result["status"], "unverified_preview")
        self.assertEqual(len(result["deadlines"]), 1)
        self.assertEqual(result["deadlines"][0]["source_fact"], {"unverified": True})

    def test_token_packet_fails_closed_without_trusted_fact_store(self):
        with self.assertRaises(RuntimeError):
            service.render_packet("heat_log", [{"kind": "temperature_f", "value": 62,
                              "source_url": "user:consented-reading", "as_of": "2026-12-07T10:00:00+00:00"}],
                                  user_id="person-1")

    def test_installed_packet_pipeline_is_used(self):
        class Pipeline:
            def render_packet(self, kind, facts, *, user_id, lang, goal_id):
                return {"kind": kind, "user_id": user_id, "stored": True}
        old = service._packet_pipeline
        try:
            service.install_packet_pipeline(Pipeline())
            result = service.render_packet("hearing_checklist", ["owned-fact"], user_id="person-1")
            self.assertTrue(result["stored"])
        finally:
            service._packet_pipeline = old


    def test_outbox_dispatch_acks_only_successful_publication(self):
        from durable_ledger import DurableLedger
        import tempfile
        from datetime import datetime, timedelta, timezone
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableLedger(Path(directory) / 'ledger.sqlite')
            future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
            action = ledger.propose_action('u', type='hearing_reminder', tier='A',
                payload={'calendar_id': 'default', 'starts_at': future}, preview='Reminder', proposed_by='outside_ai')
            old_ledger, old_publisher = service._ledger, service._event_publisher
            delivered = []
            try:
                service._ledger = ledger
                service.install_event_publisher(lambda topic, payload, event_id: delivered.append((topic, event_id)))
                result = service.dispatch_ledger_events()
                self.assertEqual(result['delivered'], 1)
                self.assertEqual(delivered[0][0], 'action.proposed')
                self.assertEqual(ledger.pending_events(), [])
            finally:
                service._ledger, service._event_publisher = old_ledger, old_publisher

    def test_dispatch_keeps_event_when_publisher_fails(self):
        from durable_ledger import DurableLedger
        import tempfile
        from datetime import datetime, timedelta, timezone
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableLedger(Path(directory) / 'ledger.sqlite')
            ledger.propose_action('u', type='hearing_reminder', tier='A',
                payload={'calendar_id': 'default', 'starts_at': (datetime.now(timezone.utc)+timedelta(days=1)).isoformat()},
                preview='Reminder', proposed_by='outside_ai')
            old_ledger, old_publisher = service._ledger, service._event_publisher
            try:
                service._ledger = ledger
                service.install_event_publisher(lambda *_: (_ for _ in ()).throw(RuntimeError('offline')))
                with self.assertRaises(RuntimeError):
                    service.dispatch_ledger_events()
                self.assertEqual(len(ledger.pending_events()), 1)
            finally:
                service._ledger, service._event_publisher = old_ledger, old_publisher


    def test_verified_summons_creates_module_reminder_proposal(self):
        old = service._ledger
        captured = {}
        class Store:
            def propose_action(self, user_id, **kwargs):
                captured.update(user_id=user_id, **kwargs)
                return {'status': 'proposed', 'action_id': 'a1', 'plan_hash': 'hash'}
        try:
            service._ledger = Store()
            report = {'report_id': 'r1', 'kind': 'summons', 'state': 'verified',
                      'subject_key': {'type': 'summons_number', 'value': 'hmac-sha256:' + 'a' * 64},
                      'claim': {'field': 'hearing_date', 'value': '2026-12-20'}}
            verification = {'verification_id': 'v1', 'report_id': 'r1', 'result': 'verified', 'official_status': 'agrees',
                            'check_id': 'deadlines.summons@0.1.0',
                            'sources': [{'dataset_id': 'jz4z-kudi', 'row_ref': 'oath-row', 'as_of': '2026-12-07T10:00:00-05:00'}]}
            result = service.handle_verified_summons(report, verification, user_id='u1',
                calendar_id='default', now='2026-12-07T12:00:00-05:00')
            self.assertEqual(result['status'], 'proposed')
            self.assertEqual(captured['proposed_by'], 'module')
            self.assertEqual(captured['payload']['starts_at'], '2026-12-19T09:00:00-05:00')
            self.assertEqual(captured['payload']['verification_id'], 'v1')
        finally:
            service._ledger = old

    def test_verified_summons_rejects_unverified_or_mismatched_evidence(self):
        report = {'report_id': 'r1', 'kind': 'summons', 'state': 'verified',
                  'claim': {'field': 'hearing_date', 'value': '2026-12-20'}}
        verification = {'report_id': 'other', 'result': 'verified', 'official_status': 'agrees',
                        'check_id': 'deadlines.summons@0.1.0',
                            'sources': [{'dataset_id': 'jz4z-kudi', 'row_ref': 'oath-row', 'as_of': '2026-12-07T10:00:00-05:00'}]}
        with self.assertRaises(ValueError):
            service.handle_verified_summons(report, verification, user_id='u1', calendar_id='default')


if __name__ == "__main__":
    unittest.main()
