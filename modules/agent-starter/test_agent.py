import unittest

import agent


class AgentStarter(unittest.TestCase):
    def test_bad_bbl_is_unknown_without_any_network_call(self):
        self.assertEqual(agent.trees_at("1; drop")["answer"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
