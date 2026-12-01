#!/usr/bin/env python3
"""Check every module folder (folders starting with "_" are skipped).

A README is required. A manifest and tests are optional.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from foundation import manifest  # noqa: E402


def main():
    failed = 0
    modules = sorted(p for p in (ROOT / "modules").iterdir() if p.is_dir() and not p.name.startswith(("_", ".")))
    for folder in modules:
        errors, warnings = [], []
        path = folder / "manifest.json"
        if path.exists():
            try:
                errors, warnings = manifest.validate(json.loads(path.read_text(encoding="utf-8")), folder.name)
            except (OSError, ValueError) as problem:
                errors = [f"manifest.json: {problem}"]
        if not (folder / "README.md").exists():
            errors.append("README.md is missing")
        if not list(folder.glob("test_*.py")):
            warnings.append("no test_*.py file")
        print(f"{'FAIL' if errors else 'ok  '} {folder.name}")
        for line in errors:
            print(f"     error: {line}")
        for line in warnings:
            print(f"     warning: {line}")
        failed += bool(errors)
    print(f"{len(modules)} module(s), {failed} failing")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
