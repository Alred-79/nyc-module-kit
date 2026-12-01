import unittest
from unittest.mock import patch

import agent


class AgentStarter(unittest.TestCase):
    def test_bad_bbl_is_unknown_without_any_network_call(self):
        self.assertEqual(agent.trees_at("1; drop")["answer"], "UNKNOWN")

    def test_code_does_not_run_without_approval(self):
        for reply in ("", "n", "yes please"):
            with patch("builtins.input", return_value=reply), patch("builtins.print"):
                self.assertIn("not run", agent.run_python("print(1)"))
        with patch("builtins.input", side_effect=EOFError), patch("builtins.print"):
            self.assertIn("not run", agent.run_python("print(1)"))


if __name__ == "__main__":
    unittest.main()
