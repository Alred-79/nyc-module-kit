"""Offline release checks. Run python3 -m unittest discover -s scripts -p test_publish_phone.py."""

from pathlib import Path
import tempfile
import unittest

from publish_phone import upload


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "app.123.js").write_text("ok")
        (self.root / "index.html").write_text('<script src="/app.123.js"></script>')
        self.calls = []

    def aws(self, *args):
        self.calls.append(args)
        return {"Invalidation": {"Id": "example"}}

    def test_switches_index_after_assets_and_waits_for_edge(self):
        upload(self.root, "test-bucket", "DIST", self.aws)
        self.assertEqual([call[:2] for call in self.calls], [
            ("s3", "sync"), ("s3", "cp"), ("cloudfront", "create-invalidation"), ("cloudfront", "wait")
        ])
        self.assertIn("index.html", self.calls[0])
        self.assertNotIn("--delete", self.calls[0])
        self.assertIn("s3://test-bucket/index.html", self.calls[1])
        self.assertIn("no-cache", self.calls[1])

    def test_missing_bundle_stops_before_any_upload(self):
        (self.root / "app.123.js").unlink()
        with self.assertRaisesRegex(ValueError, "Missing local"):
            upload(self.root, "test-bucket", "DIST", self.aws)
        self.assertEqual(self.calls, [])

    def test_interrupted_asset_upload_preserves_current_entry(self):
        def fail(*args):
            self.calls.append(args)
            raise RuntimeError("unavailable")
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            upload(self.root, "test-bucket", "DIST", fail)
        self.assertEqual(len(self.calls), 1)
