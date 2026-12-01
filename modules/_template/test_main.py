import unittest

import main


class Starter(unittest.TestCase):
    def test_says_unknown_without_evidence(self):
        self.assertEqual(main.my_function("4022210001")["answer"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
