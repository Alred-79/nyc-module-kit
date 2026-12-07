import subprocess
import sys
import unittest
from pathlib import Path


class DemoWalk(unittest.TestCase):
    def test_demo_runs_and_prints_walk_and_photo_results(self):
        run = subprocess.run(
            [sys.executable, "-m", "intelligence.demo_walk"],
            cwd=Path(__file__).resolve().parent,
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("gate=cooldown_active, dependencies=none", run.stdout)
        self.assertIn("suggestion=Side Street Coffee", run.stdout)
        self.assertIn('Clear match: {"status": "supported"', run.stdout)
        self.assertIn('Blurry: {"status": "unsupported"', run.stdout)
        self.assertIn('Wrong street: {"status": "unsupported"', run.stdout)
