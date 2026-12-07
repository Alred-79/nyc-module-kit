import unittest

from evaluation import evaluate_fixture


class EvaluationTests(unittest.TestCase):
    def test_persisted_synthetic_cases(self):
        result = evaluate_fixture()
        self.assertEqual(result["kind"], "synthetic_only")
        self.assertGreaterEqual(result["n_cases"], 20)
        self.assertGreaterEqual(result["n_poisoned"], 10)
        self.assertEqual(result["poisoned_blocked"], result["n_poisoned"], result["cases"])
        self.assertEqual(result["passed"], result["n_cases"], result["cases"])


if __name__ == "__main__":
    unittest.main()
