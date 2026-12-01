import csv
import importlib.util
import unittest
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "data-sources" / "catalog"
spec = importlib.util.spec_from_file_location("build_catalog", CATALOG / "build_catalog.py")
build_catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_catalog)


class Catalog(unittest.TestCase):
    def test_every_field_is_made_safe_for_spreadsheets(self):
        for start in ("=", "+", "-", "@", "\t=", "\r\n+", "\x00@"):
            bad = start + "cmd|x"
            item = {
                "resource": {"id": "abcd-1234", "name": bad, "type": bad, "provenance": bad,
                             "attribution": bad, "data_updated_at": bad, "description": bad},
                "classification": {"domain_category": bad},
                "permalink": bad,
            }
            row = build_catalog.to_row("example.org", item)
            for key, value in row.items():
                self.assertFalse(value.startswith(build_catalog.FORMULA_STARTS), (key, value))
                self.assertTrue(value.isprintable(), (key, value))

    def test_malformed_ids_are_skipped_not_rewritten(self):
        for uid in ("=abcd-1234", "abcd-1234\t", " abcd-1234", "abcd-1234/../x", "", None):
            self.assertIsNone(build_catalog.to_row("example.org", {"resource": {"id": uid}}), uid)
        row = build_catalog.to_row("example.org", {"resource": {"id": "abcd-1234", "type": "dataset"}})
        self.assertEqual(row["id"], "abcd-1234")
        self.assertEqual(row["api_url"], "https://example.org/resource/abcd-1234.json")

    def test_committed_ids_are_well_formed_and_unique(self):
        for path in CATALOG.glob("*.csv"):
            with path.open(newline="", encoding="utf-8") as handle:
                ids = [row["id"] for row in csv.DictReader(handle)]
            if not path.name.startswith("gis_"):  # map layers use a different ID format
                self.assertTrue(all(build_catalog.ID_SHAPE.fullmatch(i) for i in ids), path.name)
            self.assertEqual(len(ids), len(set(ids)), path.name)

    def test_committed_files_are_safe(self):
        for path in CATALOG.glob("*.csv"):
            with path.open(newline="", encoding="utf-8") as handle:
                for row in csv.reader(handle):
                    for value in row:
                        self.assertFalse(value.startswith(build_catalog.FORMULA_STARTS), (path.name, value))
                        self.assertTrue(value.isprintable(), (path.name, value))


if __name__ == "__main__":
    unittest.main()
