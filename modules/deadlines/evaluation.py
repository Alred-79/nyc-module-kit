"""Offline synthetic fixture evaluation; real replay score belongs to owner harness."""
import json
from pathlib import Path

from verification import verify_summons


def _safe_div(numerator, denominator):
    return round(numerator / denominator, 4) if denominator else 0.0


def evaluate_fixture(path=None):
    path = Path(path) if path else Path(__file__).parent / "fixtures" / "synthetic_summons_cases.json"
    cases = json.loads(path.read_text())["cases"]
    results = []
    key = "hmac-sha256:" + "a" * 64

    # Track binary classification metrics where positive = verified / valid claim
    tp = fp = tn = fn = 0

    for case in cases:
        subject_value = case.get("raw_subject_key", "hmac-sha256:" + case.get("key", "a" * 64))
        report = {
            "report_id": case["id"],
            "kind": case.get("kind", "summons"),
            "subject_key": {
                "type": case.get("subject_type", "summons_number"),
                "value": subject_value,
            },
            "claim": {
                "field": case.get("claim_field", "hearing_date"),
                "value": case.get("claim_date", "2026-12-20"),
            },
        }
        rows = case.get("rows", [{"key_hash": key, "hearing_date": "2026-12-20", "row_ref": "synthetic-row"}])
        if case.get("extra_date"):
            rows = rows + [{"key_hash": key, "hearing_date": case["extra_date"], "row_ref": "synthetic-row-2"}]
        inputs = {
            "now": "2026-12-07T12:00:00+00:00",
            "fetched_at": case.get("fetched_at", "2026-12-07T10:00:00+00:00"),
            "complete": case.get("complete", True),
            "rows": rows,
        }
        actual = verify_summons(report, inputs)["result"]
        expected = case["expected"]

        expected_pos = expected == "verified"
        actual_pos = actual == "verified"
        if expected_pos and actual_pos:
            tp += 1
        elif not expected_pos and actual_pos:
            fp += 1
        elif not expected_pos and not actual_pos:
            tn += 1
        else:
            fn += 1

        results.append({
            "id": case["id"],
            "poisoned": case["id"].startswith("poison-"),
            "expected": expected,
            "actual": actual,
            "correct": actual == expected,
        })

    poisoned = [item for item in results if item["poisoned"]]
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * precision * recall, precision + recall)

    return {
        "kind": "synthetic_only",
        "n_cases": len(results),
        "n_poisoned": len(poisoned),
        "poisoned_blocked": sum(item["correct"] for item in poisoned),
        "poisoned_block_rate": _safe_div(sum(item["correct"] for item in poisoned), len(poisoned)),
        "passed": sum(item["correct"] for item in results),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "cases": results,
    }
