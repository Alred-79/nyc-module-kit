"""Offline synthetic fixture evaluation; real replay score belongs to owner harness."""
import json
from pathlib import Path

from verification import verify_summons


def evaluate_fixture(path=None):
    path = Path(path) if path else Path(__file__).parent / "fixtures" / "synthetic_summons_cases.json"
    cases = json.loads(path.read_text())["cases"]
    results = []
    key = "hmac-sha256:" + "a" * 64
    for case in cases:
        report = {"report_id": case["id"], "kind": case.get("kind", "summons"),
                  "subject_key": {"type": "summons_number", "value": "hmac-sha256:" + case.get("key", "a" * 64)},
                  "claim": {"field": "hearing_date", "value": case.get("claim_date", "2026-12-20")}}
        rows = case.get("rows", [{"key_hash": key, "hearing_date": "2026-12-20", "row_ref": "synthetic-row"}])
        if case.get("extra_date"):
            rows = rows + [{"key_hash": key, "hearing_date": case["extra_date"], "row_ref": "synthetic-row-2"}]
        inputs = {"now": "2026-12-07T12:00:00+00:00",
                  "fetched_at": case.get("fetched_at", "2026-12-07T10:00:00+00:00"),
                  "complete": case.get("complete", True), "rows": rows}
        actual = verify_summons(report, inputs)["result"]
        results.append({"id": case["id"], "expected": case["expected"], "actual": actual,
                        "correct": actual == case["expected"]})
    return {"kind": "synthetic_only", "n_cases": len(results),
            "passed": sum(item["correct"] for item in results), "cases": results}
