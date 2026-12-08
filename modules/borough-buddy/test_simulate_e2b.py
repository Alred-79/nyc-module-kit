import unittest
from unittest import mock

import simulate_e2b


class SimulateE2BTest(unittest.TestCase):
    def test_local_run_is_deterministic_and_bounded(self):
        first = simulate_e2b.simulate_locally(60, 3)
        self.assertEqual(first, simulate_e2b.simulate_locally(60, 3))
        self.assertEqual(first["resident_count"], 60)
        self.assertLessEqual(first["placed_count"], 60)

    def test_e2b_run_requires_a_key(self):
        with mock.patch.dict("os.environ", {}, clear=True), self.assertRaises(SystemExit):
            simulate_e2b.main(["--residents", "20"])


if __name__ == "__main__":
    unittest.main()
