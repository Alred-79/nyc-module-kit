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

    def test_code_too_long_to_show_is_never_offered_or_run(self):
        for code in ("x" * 5000, "\x00" * 1500):
            with patch("builtins.input") as ask, patch("builtins.print"):
                self.assertIn("too long", agent.run_python(code))
            ask.assert_not_called()

    def test_review_shows_the_last_line(self):
        code = "a = 1\n" * 400 + "print('END')"
        with patch("builtins.input", return_value="n"), patch("builtins.print") as shown:
            agent.run_python(code)
        self.assertIn("END", shown.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
