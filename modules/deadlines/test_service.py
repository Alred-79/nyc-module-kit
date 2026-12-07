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


if __name__ == "__main__":
    unittest.main()
