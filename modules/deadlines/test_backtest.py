import unittest

from backtest import measure_lead_time


class BacktestTests(unittest.TestCase):
    def test_lead_time_uses_new_york_date_and_deduplicates(self):
        a, b = "hmac-sha256:" + "a" * 64, "hmac-sha256:" + "b" * 64
        records = [
            {"key_hash": a, "hearing_date": "2026-12-20", "first_seen_at": "2026-12-10T03:00:00+00:00"},
            {"key_hash": a, "hearing_date": "2026-12-20", "first_seen_at": "2026-12-10T03:00:00+00:00"},
            {"key_hash": b, "hearing_date": "2026-12-12", "first_seen_at": "2026-12-10T12:00:00+00:00"},
            {"key_hash": "bad", "hearing_date": "2026-12-12", "first_seen_at": "2026-12-10T12:00:00+00:00"},
        ]
        result = measure_lead_time(records)
        self.assertEqual(result["n_observed"], 2)
        self.assertEqual(result["n_unknown"], 1)
        self.assertEqual(result["median_days"], 6.5)  # Dec 10 UTC is Dec 9 in New York.
        self.assertEqual(result["fraction_at_least_minimum"], 0.5)

    def test_missing_history_is_unknown(self):
        result = measure_lead_time([])
        self.assertIsNone(result["median_days"])
        self.assertIsNone(result["fraction_at_least_minimum"])


if __name__ == "__main__":
    unittest.main()
