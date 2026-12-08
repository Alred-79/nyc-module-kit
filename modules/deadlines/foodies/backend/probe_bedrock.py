"""Exercise the app's deployed planner path from a development machine with synthetic evidence."""

import argparse
import json
import os
import sys

from botocore.exceptions import ClientError

from .agent import explain_with_bedrock
from .domain import recommend


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run the Foodies Deep Agent against AWS Bedrock with a synthetic Midtown report. AWS inference charges apply."
    )
    parser.parse_args(argv)
    if not os.getenv("BEDROCK_MODEL_ID"):
        parser.error("Set BEDROCK_MODEL_ID to the authorized model or inference profile.")
    fixture = recommend(
        {
            "date": "2026-12-08",
            "start_time": "12:00",
            "end_time": "14:00",
            "cuisine": "Vegetarian",
            "area": "Midtown",
            "permit_borough": "All boroughs",
        }
    )
    try:
        reply = explain_with_bedrock(
            fixture,
            "Compare competition around Bryant Park South and Grand Central East. Use the market specialist.",
        )
    except Exception as exc:
        # Do not dump prompts, profile account IDs or SDK response bodies to the terminal.
        error = exc if isinstance(exc, ClientError) else exc.__cause__
        reason = type(exc).__name__
        if isinstance(error, ClientError):
            code = error.response.get("Error", {}).get("Code", "")
            if isinstance(code, str) and code.isalnum() and len(code) <= 80:
                reason = code
        print(f"No grounded Bedrock response was verified ({reason}).", file=sys.stderr)
        return 1
    print(json.dumps({"evidence_mode": "synthetic", **reply}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
