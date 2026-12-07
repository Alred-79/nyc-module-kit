"""Generate a synthetic replan review sheet and run the checks behind it."""
import argparse
import csv
from datetime import datetime, timedelta
import json
from pathlib import Path

from replay import build_fixture


def evaluate():
    """Cross five meetup windows with ten route and venue conditions."""
    cases = ("unchanged end", "one minute earlier", "halfway cutoff",
             "one minute after start", "exactly at start", "before start",
             "missing route", "timezone missing", "unverified hours", "no step-free access")
    baseline = datetime.fromisoformat("2026-12-12T14:00:00-05:00")
    rows = []
    for schedule, duration in enumerate((30, 45, 60, 90, 120), start=1):
        start = baseline + timedelta(minutes=(schedule - 1) * 10)
        end = start + timedelta(minutes=duration)
        cutoffs = (end, end - timedelta(minutes=1), start + (end - start) / 2,
                   start + timedelta(minutes=1), start, start - timedelta(minutes=1),
                   None, end.replace(tzinfo=None), end, end)
        for index, (name, cutoff) in enumerate(zip(cases, cutoffs), start=1):
            service, plan, event, _ = build_fixture(
                [start.isoformat(), end.isoformat()], lambda *_: cutoff
            )
            if name == "unverified hours":
                service.venues[1]["opening_hours_verified"] = False
            if name == "no step-free access":
                service.venues[1]["step_free"] = False
            pid = plan["plan_id"]
            members = plan["participants"]
            for member in members:
                service.respond(pid, member, "accept", 1)
            service.solve_group(pid)
            response = service.route_affected(dict(event))
            expected = "changed" if index <= 4 else "no_feasible_replan"
            expected_end = cutoff.isoformat() if index <= 4 else end.isoformat()
            pending = service.solve_group(pid)
            after = service.list_matches(members[0])[0]
            member_states = set(after["member_status"].values())
            checks = {
                "expected_result": response["status"] == expected,
                "checked_end": after["end"] == expected_end,
                "original_start_preserved": after["start"] == start.isoformat(),
                "right_venue": after["venue_id"] == ("fixture-courtyard" if index <= 4 else "fixture-plaza"),
                "right_version": after["version"] == (2 if index <= 4 else 1),
                "approval_gate": (pending["status"], member_states) ==
                    (("waiting", {"waiting"}) if index <= 4 else ("confirmed", {"accepted"})),
            }
            evidence = {
                "reason": response["reason"], "version": after["version"],
                "state": after["status"], "venue": after["venue"]["name"],
                "start": after["start"], "end": after["end"],
                "member_states": list(after["member_status"].values()),
            }
            rows.append({
                "id": f"route-{schedule}-{index:02}", "condition": name, "original_end": end.isoformat(),
                "synthetic_cutoff": cutoff.isoformat() if cutoff is not None else "",
                "expected": expected, "expected_end": expected_end,
                "automation": "pass" if all(checks.values()) else "fail",
                "failed_checks": ", ".join(key for key, ok in checks.items() if not ok),
                "observed": json.dumps(evidence, sort_keys=True),
                "review_constraints": "", "review_explanation": "", "review_privacy": "",
                "reviewer": "", "review_notes": "",
            })
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    rows = evaluate()
    with args.csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    passed = sum(row["automation"] == "pass" for row in rows)
    print(f"{passed}/{len(rows)} automated checks passed. Human review fields are blank.")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
