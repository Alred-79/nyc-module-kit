import json
import tempfile
import unittest
from pathlib import Path

from foundation import facts, manifest, places, snapshots

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "modules" / "tree-card" / "manifest.json").read_text())


def geosearch(*results):
    features = [
        {"geometry": {"coordinates": [-73.8, 40.7]},
         "properties": {"housenumber": house, "label": house, "addendum": {"pad": {"bbl": bbl, "bin": bin_}}}}
        for house, bbl, bin_ in results
    ]
    return lambda url: json.dumps({"features": features}).encode()


class Snapshots(unittest.TestCase):
    def test_log_grows_and_first_seen_is_kept(self):
        with tempfile.TemporaryDirectory() as root:
            first, _ = snapshots.save("demo", "u", root=root, fetcher=lambda u: b"[1]")
            second, _ = snapshots.save("demo", "u", root=root, fetcher=lambda u: b"[1]")
            log = (Path(root) / "demo" / "index.jsonl").read_text().splitlines()
        self.assertEqual(len(log), 2)
        self.assertEqual(second["first_seen"], first["fetched_at"])

    def test_secrets_are_not_logged(self):
        url = "https://user:pw@example.org/d.json?$$app_token=abc123&api_key=def456&bbl=4022210001"
        with tempfile.TemporaryDirectory() as root:
            snapshots.save("demo", url, root=root, fetcher=lambda u: b"[]")
            log = (Path(root) / "demo" / "index.jsonl").read_text()
        for secret in ("abc123", "def456", "pw@"):
            self.assertNotIn(secret, log)
        self.assertIn("bbl=4022210001", log)

    def test_only_known_safe_query_values_are_logged(self):
        for query in ("sig=zzz9", "pwd=zzz9", "zzz9", "bbl=4022210001;api_key=zzz9",
                      "$where=token%3Dzzz9", "$select=a%26k%3Dzzz9"):
            self.assertNotIn("zzz9", snapshots.redact("https://example.org/d.json?" + query), query)
        safe = "https://example.org/d.json?bbl=4022210001&$order=tree_id&$limit=500"
        self.assertEqual(snapshots.redact(safe), safe)

    def test_plain_http_is_refused_first_and_after_redirects(self):
        with self.assertRaises(ValueError):
            snapshots.fetch("http://example.org/")
        handler = snapshots._HttpsRedirects()
        with self.assertRaises(ValueError):
            handler.redirect_request(None, None, 302, "", {}, "http://example.org/")

    def test_unsafe_source_id_is_refused(self):
        with self.assertRaises(ValueError):
            snapshots.save("../x", "u", fetcher=lambda u: b"")


class Places(unittest.TestCase):
    def test_exact_house_number_matches(self):
        found = places.resolve_address("108-05 70 Avenue", geosearch(("108-05", "4022210001", "4052307")))
        self.assertEqual(found["bbl"], "4022210001")

    def test_two_lots_is_unsure(self):
        fetcher = geosearch(("120", "1000477501", "1001026"), ("120", "3000010001", "3000001"))
        self.assertFalse(places.resolve_address("120 Broadway", fetcher)["matched"])

    def test_wrong_house_number_is_unsure(self):
        fetcher = geosearch(("12", "1000477501", "1001026"))
        self.assertFalse(places.resolve_address("120 Broadway", fetcher)["matched"])

    def test_placeholder_bin_is_dropped(self):
        found = places.resolve_address("1 A St", geosearch(("1", "4022210001", "4000000")))
        self.assertIsNone(found["bin"])


class Facts(unittest.TestCase):
    def test_answer_without_evidence_is_unknown(self):
        self.assertEqual(facts.reply("yes", "guess", [])["answer"], "UNKNOWN")


class Manifest(unittest.TestCase):
    def test_example_passes(self):
        self.assertEqual(manifest.validate(EXAMPLE, "tree-card")[0], [])

    def test_unsafe_or_incomplete_manifest_fails(self):
        safety = {"personal_data": "collected", "acts_without_approval": True}
        errors = manifest.validate(dict(EXAMPLE, safety=safety, does=""), "tree-card")[0]
        for word in ("personal_data", "acts_without_approval", "does"):
            self.assertTrue(any(word in e for e in errors), word)

    def test_shared_parts_are_optional_and_consent_is_allowed(self):
        small = {"module": "x-app", "version": "0.1.0", "does": "d", "for": "f",
                 "safety": {"personal_data": "with-consent", "acts_without_approval": False}}
        errors, warnings = manifest.validate(small, "x-app")
        self.assertEqual(errors, [])
        self.assertEqual(len(warnings), 4)


if __name__ == "__main__":
    unittest.main()
