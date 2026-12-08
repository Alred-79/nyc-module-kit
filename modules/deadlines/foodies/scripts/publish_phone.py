"""Publish the Foodies desktop site to an existing Ohio stack."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MOBILE = ROOT / "mobile"
REGION = "us-east-2"


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        src = dict(attrs).get("src")
        if tag == "script" and src:
            self.urls.append(src)


def validate_index(directory):
    index = directory / "index.html"
    parser = Scripts()
    parser.feed(index.read_text())
    if not parser.urls:
        raise ValueError("Expo export has no entry script")
    for src in parser.urls:
        name = urlsplit(src)
        asset = (directory / name.path.lstrip("/")).resolve()
        if name.netloc or name.scheme or not asset.is_relative_to(directory.resolve()) or not asset.is_file():
            raise ValueError(f"Missing local entry script: {src}")
    return parser.urls


def export_web(directory, origin, client_id):
    if not client_id or urlsplit(origin).scheme != "https" or not urlsplit(origin).hostname:
        raise ValueError("Set the HTTPS Foodies URL and Cognito public client ID")
    env = {key: val for key, val in os.environ.items() if not key.startswith("EXPO_PUBLIC_")}
    env.update(CI="1", EXPO_NO_DOTENV="1", EXPO_PUBLIC_API_URL=origin,
               EXPO_PUBLIC_COGNITO_CLIENT_ID=client_id, EXPO_PUBLIC_AWS_REGION=REGION)
    expo = MOBILE / "node_modules/.bin/expo"
    if not expo.is_file():
        raise RuntimeError("Install locked mobile dependencies with npm ci in mobile/ first.")
    subprocess.run([str(expo), "export", "--platform", "web", "--output-dir", str(directory)],
                   check=True, cwd=MOBILE, env=env)
    return validate_index(directory)


def upload(directory, bucket, distribution, aws):
    validate_index(directory)
    target = f"s3://{bucket}/"
    # Old entry pages and open tabs can still request their fingerprinted chunks.
    aws("s3", "sync", str(directory), target, "--exclude", "index.html",
        "--exclude", "favicon.ico", "--exclude", "metadata.json",
        "--cache-control", "public,max-age=31536000,immutable", "--only-show-errors")
    for name in ("favicon.ico", "metadata.json", "index.html"):
        if (directory / name).is_file():
            aws("s3", "cp", str(directory / name), target + name,
                "--cache-control", "no-cache", "--only-show-errors")
    invalidation = aws("cloudfront", "create-invalidation", "--distribution-id", distribution,
                       "--paths", "/*")["Invalidation"]["Id"]
    print("Waiting for CloudFront to serve the new entry point…", flush=True)
    aws("cloudfront", "wait", "invalidation-completed", "--distribution-id", distribution,
        "--id", invalidation)


def verify(origin, entries, expected_index):
    app_paths = ("/", "/saved", "/compare", "/compliance")
    for path in (*app_paths, *entries, "/health"):
        with urlopen(Request(origin + path, headers={"User-Agent": "Foodies/1.0"}), timeout=30) as res:
            if res.status != 200:
                raise RuntimeError(f"{path} returned HTTP {res.status}")
            if path in app_paths and res.read() != expected_index:
                raise RuntimeError(f"{path} does not serve this release's Expo entry page")
            if path in entries and "javascript" not in res.headers.get("Content-Type", ""):
                raise RuntimeError("CloudFront did not return a JavaScript entry bundle")
            if path == "/health":
                health = json.load(res)
                if health.get("status") != "ok" or health.get("mode") != "live":
                    raise RuntimeError("The Foodies origin does not serve a healthy live API")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stack", help="Existing CloudFormation stack in us-east-2")
    parser.add_argument("--profile", default="blueprint",
                        help="Named AWS CLI v2 profile (defaults to blueprint)")
    args = parser.parse_args()
    binary = os.environ.get("SCOUT_AWS_CLI") or shutil.which("aws")
    if not binary or not args.profile.strip():
        parser.error("A named AWS profile and AWS CLI v2 are required (set SCOUT_AWS_CLI if needed).")

    def aws(*command):
        result = subprocess.run([binary, "--no-cli-pager", "--profile", args.profile, "--region", REGION,
                                 "--output", "json", *command], check=True, text=True, stdout=subprocess.PIPE)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    stack = aws("cloudformation", "describe-stacks", "--stack-name", args.stack)["Stacks"][0]
    outputs = {item["OutputKey"]: item["OutputValue"] for item in stack["Outputs"]}
    required = ("WebBucket", "DistributionId", "PhoneUrl", "ClientId")
    missing = [key for key in required if not outputs.get(key)]
    if missing:
        parser.error("CloudFront web hosting must be enabled on this stack. Missing outputs: " + ", ".join(missing))
    origin = outputs["PhoneUrl"].rstrip("/")
    with tempfile.TemporaryDirectory(prefix="foodies-web-") as temp:
        directory = Path(temp)
        entries = export_web(directory, origin, outputs["ClientId"])
        upload(directory, outputs["WebBucket"], outputs["DistributionId"], aws)
        verify(origin, entries, (directory / "index.html").read_bytes())
    print("Open Foodies in your desktop browser at " + origin, flush=True)


if __name__ == "__main__":
    main()
