import time
import unittest
from unittest.mock import patch
from urllib.error import URLError

from backend.transit_alerts import SOURCE_URL, current_alerts


class TransitAlertTests(unittest.TestCase):
    def setUp(self):
        self.now = int(time.time())
        self.sites = [{"id": "grand", "routes": ["4", "5"]}, {"id": "bryant", "routes": ["F"]}]

    def alert(self, title, route, *, period=None, stop=None):
        selector = {"agency_id": "MTASBWY", "route_id": route}
        if stop:
            selector["stop_id"] = stop
        return {"alert": {
            "header_text": {"translation": [{"language": "en-html", "text": "<b>Other version</b>"},
                                            {"language": "en", "text": title}]},
            "informed_entity": [selector],
            "active_period": [] if period is None else [period],
        }}

    def snapshot(self, entities, stamp=None):
        feed = {"header": {"timestamp": stamp or self.now}, "entity": entities}
        with patch("backend.adapters.get_json", return_value=(feed, "test-retrieval")) as fetch:
            result = current_alerts(self.sites)
            fetch.assert_called_once_with(SOURCE_URL, cache_seconds=45)
        return result

    def test_current_route_matches_ignore_other_stops_expired_and_future_alerts(self):
        entities = [self.alert("Delays on 4", "4", period={"start": self.now - 100}),
                    self.alert("Delays on 4", "4"), self.alert("Different stop", "4", stop="232"),
                    self.alert("Tomorrow", "5", period={"start": self.now + 100}),
                    self.alert("Ended", "F", period={"end": self.now - 1}), self.alert("Unrelated line", "1")]
        result = self.snapshot(entities)
        self.assertEqual(result["status"], "current")
        self.assertEqual(result["by_candidate"], {"grand": [{"text": "Delays on 4", "routes": ["4"]}], "bryant": []})
        self.assertEqual(result["retrieved_at"], "test-retrieval")

    def test_stale_and_error_are_distinct_from_a_current_empty_feed(self):
        self.assertEqual(self.snapshot([])["status"], "current")
        for offset in (-310, 120):
            result = self.snapshot([self.alert("Old feed", "4")], self.now + offset)
            self.assertEqual(result["status"], "unavailable")
            self.assertIsNotNone(result["observed_at"])
            self.assertEqual(result["by_candidate"]["grand"], [])
        with patch("backend.adapters.get_json", side_effect=URLError("unavailable")):
            self.assertEqual(current_alerts(self.sites)["status"], "unavailable")

    def test_caps_and_no_request_without_mapped_routes(self):
        result = self.snapshot([self.alert(str(i), "4") for i in range(9)])
        self.assertEqual(len(result["by_candidate"]["grand"]), 3)
        with patch("backend.adapters.get_json") as fetch:
            result = current_alerts([{"id": "unknown"}])
            fetch.assert_not_called()
            self.assertEqual(result["status"], "unavailable")
