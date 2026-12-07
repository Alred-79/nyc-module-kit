"""Deterministic summons check over sanitized, host-supplied snapshots.

No fetching, raw summons numbers, media, names, model calls or action tools.
"""
from datetime import date, datetime, timedelta
from uuid import uuid4
import re


def _time(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return parsed


def verify_summons(report, inputs):
    """Inputs: now, fetched_at, complete, rows, optional sandbox_run_id.

    Rows contain key_hash, hearing_date and opaque row_ref only. The trusted
    adapter must consent-check and HMAC the same summons key on both sides.
    A BBL alone cannot identify a person's summons and is never sufficient.
    """
    result = dict(verification_id=str(uuid4()), report_id=report.get("report_id") if isinstance(report, dict) else None,
                  check_id="deadlines.summons@0.1.0", sources=[], result="unverifiable",
                  official_status="silent", score={"replay_precision": None,
                  "replay_recall": None, "n_cases": 0, "scored_at": None},
                  explanation="No usable exact summons match.",
                  sandbox_run_id=inputs.get("sandbox_run_id") if isinstance(inputs, dict) else None,
                  ran_at=None)
    try:
        now = _time(inputs["now"])
        result["ran_at"] = now.isoformat()
        age = now - _time(inputs["fetched_at"])
        if not inputs.get("complete") or not timedelta(0) <= age <= timedelta(days=2):
            result["explanation"] = "Snapshot incomplete, stale or future-dated."
            return result
        subject = report["subject_key"]
        claim = report["claim"]
        if report.get("kind") != "summons" or subject["type"] != "summons_number":
            return result
        key = subject["value"]
        if not isinstance(key, str) or not key.startswith("hmac-sha256:") or len(key) != 76:
            return result
        int(key[12:], 16)
        if claim["field"] != "hearing_date":
            return result
        claimed_date = date.fromisoformat(claim["value"])
        rows = [r for r in inputs["rows"] if r.get("key_hash") == key]
        if not rows or len({r["hearing_date"] for r in rows}) != 1:
            return result
        official_date = date.fromisoformat(rows[0]["hearing_date"])
        if not 2000 <= official_date.year <= now.year + 2:
            return result
        if not isinstance(rows[0]["row_ref"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", rows[0]["row_ref"]):
            return result
        result["sources"] = [{"name": "OATH Hearings Division Case Status",
                              "dataset_id": "jz4z-kudi", "row_ref": rows[0]["row_ref"],
                              "as_of": inputs["fetched_at"]}]
        agrees = claimed_date == official_date
        result.update(result="verified" if agrees else "contradicted",
                      official_status="agrees" if agrees else "disagrees",
                      explanation="Exact summons match; hearing dates " +
                      ("agree." if agrees else "differ."))
    except (KeyError, TypeError, ValueError, AttributeError):
        result["explanation"] = "Malformed or unsupported snapshot or claim."
    return result
