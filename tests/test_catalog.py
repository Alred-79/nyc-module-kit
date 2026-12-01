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
                "resource": {"id": bad, "name": bad, "type": bad, "provenance": bad,
                             "attribution": bad, "data_updated_at": bad},
                "classification": {"domain_category": bad},
                "permalink": bad,
            }
            row = build_catalog.to_row("example.org", item)
            for key, value in row.items():
                self.assertFalse(value.startswith(build_catalog.FORMULA_STARTS), (key, value))
                self.assertTrue(value.isprintable(), (key, value))

    def test_committed_files_are_safe(self):
        for path in CATALOG.glob("*.csv"):
            with path.open(newline="", encoding="utf-8") as handle:
                for row in csv.reader(handle):
                    for value in row:
                        self.assertFalse(value.startswith(build_catalog.FORMULA_STARTS), (path.name, value))
                        self.assertTrue(value.isprintable(), (path.name, value))


if __name__ == "__main__":
    unittest.main()
