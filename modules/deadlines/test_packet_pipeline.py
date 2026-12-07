import unittest
import importlib.util
from unittest.mock import patch
import subprocess
from datetime import datetime, timezone

from packet_pipeline import PacketPipeline, validate_pdf_bytes
from packets import OATH_CASES, _pdf


class PacketPipelineTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.canonical = [{"kind": "hearing_date", "value": "2026-12-20",
                           "source_url": OATH_CASES, "as_of": "2026-12-07T10:00:00+00:00"}]

        def resolve(user_id, supplied):
            self.calls.append(("resolve", user_id, supplied))
            return self.canonical

        def render(kind, lines):
            self.calls.append(("render", kind, lines))
            return {"pdf": b"%PDF-1.4\nsynthetic\n%%EOF", "sandbox_run_id": "synthetic-run"}

        def store(user_id, packet_id, pdf, digest):
            self.calls.append(("store", user_id, packet_id, pdf, digest))
            return "packet:" + packet_id

        self.pipeline = PacketPipeline(resolve_facts=resolve, render_pdf=render,
                                       store_pdf=store, validate_pdf=lambda pdf: None,
                                       clock=lambda: datetime(2026, 12, 7, tzinfo=timezone.utc))

    def test_caller_fact_fields_are_not_rendered(self):
        forged = ["fact:owned-fact-1"]
        action = self.pipeline.render_packet("hearing_checklist", forged, user_id="person-1")
        self.assertEqual(action["status"], "executed")
        self.assertEqual(action["tier"], "L")
        self.assertTrue(action["plan_hash"].startswith("sha256:"))
        self.assertEqual(action["receipt"]["sandbox_run_id"], "synthetic-run")
        self.assertEqual([call[0] for call in self.calls], ["resolve", "render", "store"])
        rendered = " ".join(self.calls[1][2])
        self.assertIn("2026-12-20", rendered)
        self.assertNotIn("owned-fact-1", rendered)
        self.assertNotIn("pdf_base64", str(action))

    def test_invalid_resolved_fact_fails_before_render(self):
        self.canonical = [{"kind": "hearing_date", "value": "2026-12-20",
                           "source_url": "https://example.com", "as_of": "2026-12-07T10:00:00+00:00"}]
        with self.assertRaises(ValueError):
            self.pipeline.render_packet("hearing_checklist", ["fact:1"], user_id="person-1")
        self.assertEqual([call[0] for call in self.calls], ["resolve"])

    def test_invalid_pdf_fails_before_storage(self):
        self.pipeline.render_pdf = lambda kind, lines: {"pdf": b"not a PDF", "sandbox_run_id": "synthetic-run"}
        with self.assertRaises(ValueError):
            self.pipeline.render_packet("hearing_checklist", ["fact:1"], user_id="person-1")
        self.assertEqual([call[0] for call in self.calls], ["resolve"])

    def test_missing_sandbox_receipt_fails_before_storage(self):
        self.pipeline.render_pdf = lambda kind, lines: {"pdf": b"%PDF-1.4\n%%EOF"}
        with self.assertRaises(ValueError):
            self.pipeline.render_packet("hearing_checklist", ["fact:1"], user_id="person-1")
        self.assertEqual([call[0] for call in self.calls], ["resolve"])

    def test_caller_supplied_fact_object_is_rejected(self):
        with self.assertRaises(ValueError):
            self.pipeline.render_packet("hearing_checklist", [{"fact_id": "fact:1"}], user_id="person-1")
        self.assertEqual(self.calls, [])

    def test_pdf_parser_rejection_prevents_storage(self):
        def reject(pdf):
            raise ValueError("unreadable")
        self.pipeline.validate_pdf = reject
        with self.assertRaises(ValueError):
            self.pipeline.render_packet("hearing_checklist", ["fact:1"], user_id="person-1")
        self.assertEqual([call[0] for call in self.calls], ["resolve", "render"])

    def test_invalid_metadata_fails_before_side_effects(self):
        with self.assertRaises(ValueError):
            self.pipeline.render_packet("hearing_checklist", ["fact:1"], user_id="person-1", goal_id={})
        self.pipeline.clock = lambda: datetime(2026, 12, 7)
        with self.assertRaises(ValueError):
            self.pipeline.render_packet("hearing_checklist", ["fact:1"], user_id="person-1")
        self.assertEqual(self.calls, [])

    def test_validator_timeout_is_rejected(self):
        with patch("packet_pipeline.subprocess.run", side_effect=subprocess.TimeoutExpired("validator", 5)):
            with self.assertRaises(ValueError):
                validate_pdf_bytes(b"%PDF-1.4\n%%EOF")

    @unittest.skipUnless(importlib.util.find_spec("pypdf") and importlib.util.find_spec("reportlab"),
                         "optional PDF dependencies not installed")
    def test_real_pdf_parser(self):
        validate_pdf_bytes(_pdf(["Synthetic test"], "Test packet"))
        with self.assertRaises(ValueError):
            validate_pdf_bytes(b"%PDF-1.4\ninvalid xref\n%%EOF")


if __name__ == "__main__":
    unittest.main()
