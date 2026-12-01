#!/usr/bin/env python3
"""Run the shared tests, then each module's tests in its own process."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    folders = [ROOT / "tests"] + sorted(p for p in (ROOT / "modules").iterdir() if p.is_dir())
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    failed = []
    for folder in folders:
        if not list(folder.glob("test_*.py")):
            continue
        print(f"== {folder.relative_to(ROOT)}", flush=True)
        run = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(folder), "-t", str(folder)],
            cwd=ROOT, env=env,
        )
        if run.returncode:
            failed.append(folder.name)
    print("all tests passed" if not failed else "failed: " + ", ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
