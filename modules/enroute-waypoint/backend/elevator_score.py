"""Run verify_elevator_out on the labelled cases and publish its score.

    python3 -m backend.elevator_score          print the score
    python3 -m backend.elevator_score --write  also save fixtures/elevator_score.json

We wrote the cases together with the rules, so the score shows the check does what we decided. It is not
a measurement of how often real riders' reports are right.
"""
import json
import sys
from datetime import datetime, timedelta

from . import mta
from .elevator_check import CHECK_ID, CONTRADICTED, UNVERIFIABLE, VERIFIED, verify_elevator_out

CASES = mta.FIXTURES.parent / "elevator_cases.json"
SCORE = mta.FIXTURES.parent / "elevator_score.json"


def load_cases():
    return json.loads(CASES.read_text())["cases"]


def build(case, data=None):
    """(report, inputs) for one labelled case."""
    data = data or mta.MtaData(use_saved=True)
    feed_time = datetime.fromisoformat(data.get("outages")["as_of"])

    def at(minutes):
        return mta.iso(feed_time + timedelta(minutes=minutes))

    def report(number, seen, **fields):
        return {"report_id": f"{case['id']}-{number}", "kind": "elevator_out",
                "subject_key": {"type": "station_equipment_id", "value": case["elevator"]},
                "claim": {"field": "status", "value": "out"}, "observed_at": at(seen), "reported_at": at(seen),
                "reporter": f"rider-{number}", "channel": "replay", "parse_confidence": 1, "region": "nyc",
                "state": "submitted", "replayed": True, "origin": "replayed",
                "confirmations": {"agree": 0, "disagree": 0, "unsure": 0}, **fields}

    main = report(0, case["seen"], **{"confirmations": {"agree": case.get("agree", 0), "unsure": 0,
                                                        "disagree": case.get("disagree", 0)},
                                      **case.get("report", {})})
    others = [report(n, r["seen"], **{k: v for k, v in r.items() if k != "seen"})
              for n, r in enumerate(case.get("riders", []), 1)]
    inputs = data.check_inputs(case["elevator"], feed_time + timedelta(minutes=case.get("now", max(case["seen"], 0))),
                               reports=others, score={})
    if case.get("feed") == "none":
        inputs["snapshots"] = []
    if case.get("history") == "none":
        inputs["history"] = []
    return main, inputs


def score(cases, check=verify_elevator_out):
    """Per-state precision and recall, and the pair published on cards (for `verified`)."""
    data = mta.MtaData(use_saved=True)
    pairs = [(c["expect"], check(*build(c, data))["result"]) for c in cases]
    states = {}
    for state in (VERIFIED, CONTRADICTED, UNVERIFIABLE):
        right = sum(1 for want, got in pairs if want == got == state)
        called, wanted = sum(got == state for _, got in pairs), sum(want == state for want, _ in pairs)
        states[state] = {"precision": right / called if called else None,
                         "recall": right / wanted if wanted else None, "cases": wanted}
    return {"check_id": CHECK_ID, "states": states,
            "published": {"replay_precision": states[VERIFIED]["precision"],
                          "replay_recall": states[VERIFIED]["recall"], "n_cases": len(cases),
                          "scored_at": data.get("outages")["as_of"]}}


if __name__ == "__main__":
    text = json.dumps(score(load_cases()), indent=2) + "\n"
    if "--write" in sys.argv[1:]:
        SCORE.write_text(text)
    print(text)
