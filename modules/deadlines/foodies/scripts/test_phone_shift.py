"""Prepare and verify the Foodies desktop pitch using the deployed API and a private pilot login."""

import argparse
import json
import math
import os
import secrets
import subprocess
import tempfile
import time
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

PITCH_SCENARIO = {"average_ticket_usd": 12, "capture_percent": 0.5, "max_orders_per_hour": 30}


def show_locations(report):
    """Check the actual service output before presenting a numeric site-health or revenue claim."""
    evidence = {e["id"]: e for e in report["evidence"]}
    modeled = 0
    for area in report["candidates"]:
        health, estimate = area.get("health"), area.get("sales_estimate")
        if not health or not estimate:
            raise SystemExit(
                "This report predates Foodies location health and sales scenarios. Deploy the backend and rerun with --refresh."
            )
        score = health["score"]
        gross = estimate["gross_usd_per_minute"]
        if area["legal_status"] == "blocked":
            if score is not None or gross is not None:
                raise SystemExit("A blocked area returned a numeric health or sales estimate.")
            print(f"  {area['name']} · blocked · {health['basis']}")
            continue
        if score is not None and not (math.isfinite(score) and 0 <= score <= 100):
            raise SystemExit("A location health score was outside 0–100.")
        score_text = (
            f"{score:g}/100 ({health['status']}, {health['coverage']:.0%} coverage)"
            if score is not None
            else "unknown"
        )
        if gross is None:
            print(
                f"  {area['name']} · location health {score_text} · gross $/min unknown · {estimate['reason']}"
            )
            continue
        orders = estimate["estimated_orders_per_hour"]
        assumptions = estimate["assumptions"]
        if (
            estimate["status"] != "modeled"
            or assumptions != PITCH_SCENARIO
            or not math.isfinite(gross)
            or orders is None
            or not 0 <= orders <= assumptions["max_orders_per_hour"]
            or not math.isclose(gross, orders * assumptions["average_ticket_usd"] / 60, abs_tol=0.02)
        ):
            raise SystemExit(
                "Modeled gross sales did not match the submitted ticket and service-capacity assumptions."
            )
        refs = estimate["evidence_ids"]
        if not refs or any(ref not in evidence for ref in refs):
            raise SystemExit("A sales estimate is missing a report-scoped evidence reference.")
        if not any(
            evidence[ref]["kind"] in {"proxy", "measurement"} and evidence[ref].get("observed_at")
            for ref in refs
        ):
            raise SystemExit("No dated traffic source supports a displayed revenue estimate.")
        if score is not None:
            modeled += 1
        print(
            f"  {area['name']} · location health {score_text} · modeled gross ${gross:.2f}/min"
            f" · {orders:g} orders/hour · {estimate['quality']}"
        )
    if not modeled:
        raise SystemExit(
            "No eligible area has both a numeric health score and a dated conditional gross-sales estimate. Inspect coverage or rerun later with --refresh."
        )


def password():
    return "Sc7!" + secrets.token_urlsafe(24)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stack", nargs="?", default="blueprint-scout-pilot")
    parser.add_argument("--profile", default="blueprint")
    parser.add_argument("--refresh", action="store_true", help="Fetch new live evidence for this pitch date.")
    args = parser.parse_args()
    cli = [
        os.environ.get("SCOUT_AWS_CLI", "aws"),
        "--profile",
        args.profile,
        "--region",
        "us-east-2",
        "--no-cli-pager",
    ]

    def aws(*command, payload=None):
        # Cognito credentials must not appear in process arguments or diagnostic output.
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json") as data:
            if payload is not None:
                json.dump(payload, data)
                data.flush()
                command = (*command, "--cli-input-json", "file://" + data.name)
            run = subprocess.run(
                [*cli, *command, "--output", "json"], capture_output=True, text=True, check=False
            )
        if run.returncode:
            raise RuntimeError(run.stderr.strip() or f"{command[0]} request failed")
        return json.loads(run.stdout) if run.stdout.strip() else {}

    stack = aws("cloudformation", "describe-stacks", "--stack-name", args.stack)["Stacks"][0]
    outputs = {r["OutputKey"]: r["OutputValue"] for r in stack["Outputs"]}
    pool, client, site = outputs["PoolId"], outputs["ClientId"], outputs["PhoneUrl"].rstrip("/")
    if urlsplit(site).scheme != "https":
        raise SystemExit("The deployed Foodies site requires HTTPS.")
    folder = Path.home() / ".config/curbside-scout" / pool
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    credentials = folder / "pilot.json"
    if credentials.exists():
        user = json.loads(credentials.read_text())
    else:
        user = {
            "site": site,
            "username": "pilot-" + secrets.token_hex(8) + "@example.invalid",
            "password": password(),
            "temporary": password(),
        }
        # Keep the identity across retries, including a failed first sign-in.
        with open(os.open(credentials, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
            json.dump(user, f, indent=2)
    if "temporary" in user:
        try:
            aws(
                "cognito-idp",
                "admin-create-user",
                payload={
                    "UserPoolId": pool,
                    "Username": user["username"],
                    "TemporaryPassword": user["temporary"],
                    "MessageAction": "SUPPRESS",
                    "UserAttributes": [{"Name": "email", "Value": user["username"]}],
                },
            )
        except RuntimeError as exc:
            if "UsernameExistsException" not in str(exc):
                raise

    def login(pw):
        return aws(
            "cognito-idp",
            "initiate-auth",
            payload={
                "ClientId": client,
                "AuthFlow": "USER_PASSWORD_AUTH",
                "AuthParameters": {"USERNAME": user["username"], "PASSWORD": pw},
            },
        )

    try:
        auth = login(user["password"])
    except RuntimeError as exc:
        if "temporary" not in user or "NotAuthorizedException" not in str(exc):
            raise
        auth = login(user["temporary"])
        if auth.get("ChallengeName") != "NEW_PASSWORD_REQUIRED":
            raise SystemExit("Unexpected first-login challenge.")
        auth = aws(
            "cognito-idp",
            "respond-to-auth-challenge",
            payload={
                "ClientId": client,
                "ChallengeName": "NEW_PASSWORD_REQUIRED",
                "Session": auth["Session"],
                "ChallengeResponses": {
                    "USERNAME": auth.get("ChallengeParameters", {}).get("USER_ID_FOR_SRP")
                    or user["username"],
                    "NEW_PASSWORD": user["password"],
                },
            },
        )
    token = auth["AuthenticationResult"]["AccessToken"]
    if "temporary" in user:
        del user["temporary"]
        with tempfile.NamedTemporaryFile("w", dir=folder, delete=False) as f:
            json.dump(user, f, indent=2)
        os.replace(f.name, credentials)
    print(f"Foodies desktop sign-in details are in {credentials}", flush=True)

    def request(path, body=None, *, method=None, idempotency=None):
        headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
        if idempotency:
            headers["Idempotency-Key"] = idempotency
        req = Request(
            site + path,
            data=None if body is None else json.dumps(body).encode(),
            headers=headers,
            method=method,
        )
        with urlopen(req, timeout=125) as response:
            return json.load(response)

    tomorrow = datetime.now(ZoneInfo("America/New_York")).date() + timedelta(days=1)
    profile = {
        "cuisine": "Vegetarian",
        "menu": "Vegetarian bowls",
        "price_band": "$10–14",
        "vehicle": "Truck",
        "permit_borough": "All boroughs",
        "permit_category": "Mobile food vending",
        "service_hours": "12:00–14:00 and 17:00–19:00",
    }
    if not request("/v1/profile"):
        request("/v1/profile", profile, method="PUT")
    shift = {
        **profile,
        "area": "Midtown",
        "date": tomorrow.isoformat(),
        "radius_m": 1000,
        "sales_scenario": PITCH_SCENARIO,
    }
    print(
        "Midtown pitch assumptions · $12 average ticket · 0.5% capture · 30 orders/hour capacity", flush=True
    )
    saved = request("/v1/reports")["reports"]
    reports = []
    # The desktop opens the newest saved shift. Lead the pitch with the lunch comparison.
    for start, end in (("17:00", "19:00"), ("12:00", "14:00")):
        payload = {**shift, "start_time": start, "end_time": end}
        prior = next(
            (
                r
                for r in saved
                if r["kind"] == "recommendation" and all(r["request"].get(k) == v for k, v in payload.items())
            ),
            None,
        )
        if prior and not args.refresh:
            report_id = prior["id"]
        else:
            digest = sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
            key = secrets.token_hex(16) if args.refresh else f"foodies-pitch-v1-{digest}"
            job = request("/v1/recommendation-jobs", payload, idempotency=key)
            deadline = time.monotonic() + 300
            while time.monotonic() < deadline:
                state = request("/v1/jobs/" + job["id"])
                if state["status"] in ("completed", "partial"):
                    break
                if state["status"] == "failed":
                    raise SystemExit("The live shift job failed. Check ECS logs, then rerun with --refresh.")
                time.sleep(2)
            else:
                raise SystemExit("The shift job exceeded the five-minute verification window.")
            report_id = state["report_id"]
        report = request("/v1/reports/" + report_id)
        dated = [
            e
            for e in report["evidence"]
            if e["kind"] in ("proxy", "measurement", "listing")
            and e.get("observed_at")
            and e.get("retrieved_at")
            and (e.get("url") or "").startswith("https://")
        ]
        if report["mode"] != "live" or not report["candidates"] or not dated:
            raise SystemExit(f"{start} shift returned without dated live provider evidence.")
        request("/v1/reports/" + report["id"] + "/save", {})
        reports.append(report)
        print(
            f"{tomorrow} {start}–{end} · {len(dated)} dated provider records · report {report['id']}",
            flush=True,
        )
        show_locations(report)
    saved_ids = {r["id"] for r in request("/v1/reports")["reports"]}
    for report in reports:
        if (
            report["id"] not in saved_ids
            or request("/v1/reports/" + report["id"])["evidence"] != report["evidence"]
        ):
            raise SystemExit("The saved shift could not be reopened with its original timestamps.")
    first, second = sorted(reports, key=lambda r: r["request"]["start_time"])
    comparison = request(
        "/v1/shift-comparisons",
        {
            "first_report_id": first["id"],
            "second_report_id": second["id"],
            "question": "Compare lunch and dinner location health, conditional gross dollars per minute, and the dated traffic evidence behind the estimates.",
        },
    )
    known = {(r["id"], e["id"]) for r in reports for e in r["evidence"]}
    citations = {(c["report_id"], c["evidence_id"]) for c in comparison["citations"]}
    if not citations.issubset(known) or {r for r, e in citations} != {first["id"], second["id"]}:
        raise SystemExit("Shift comparison did not cite evidence from both saved reports.")
    scenario = next((f for f in comparison.get("findings", []) if f["id"] == "sales.scenario"), None)
    if not scenario or {c["report_id"] for c in scenario["citations"]} != {first["id"], second["id"]}:
        raise SystemExit("The comparison did not ground its sales scenario in both reports.")
    for report in reports:
        peak = max(
            c["sales_estimate"]["gross_usd_per_minute"]
            for c in report["candidates"]
            if c["sales_estimate"]["gross_usd_per_minute"] is not None
        )
        if f"${peak:.2f}/min" not in scenario["text"]:
            raise SystemExit("The comparison lost a shift's verified gross sales rate.")
    for label, reply in (
        ("Lunch explanation", first),
        ("Dinner explanation", second),
        ("Two-shift comparison", comparison),
    ):
        planner = reply.get("planner", {})
        if (
            planner.get("source") != "bedrock"
            or not planner.get("request_id")
            or not planner.get("model_id")
            or planner.get("region") != "us-east-2"
        ):
            raise SystemExit(
                f"{label}: no verified Bedrock response. Inspect the task role, model access and worker logs."
            )
        print(
            f"{label} · Bedrock · {planner['model_id']} · {planner.get('region', '')} · AWS request {planner['request_id']}",
            flush=True,
        )
    if not comparison.get("answer") or [s["report_id"] for s in comparison["shifts"]] != [
        first["id"],
        second["id"],
    ]:
        raise SystemExit("The comparison response did not address both selected shift reports.")
    print(comparison["answer"], flush=True)
    if scenario["text"] not in comparison["answer"]:
        print(scenario["text"], flush=True)
    print(f"Open Foodies on desktop at {site} and select Saved reports to revisit both shifts.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except HTTPError as exc:
        raise SystemExit(f"Foodies API returned HTTP {exc.code} for {exc.url}.") from None
