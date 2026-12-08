"""Deploy the Foodies desktop web app and verify its live pitch in Ohio."""

import argparse
import json
import os
import subprocess
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
REGION = "us-east-2"
# Existing deployments use this ownership tag.
APP = "CurbsideScoutPhone"


@contextmanager
def registry_config(registry, token):
    """Supply registry auth to one CLI invocation on the originally selected engine."""
    original = Path(os.environ.get("DOCKER_CONFIG") or Path.home() / ".docker").expanduser().resolve()
    context = subprocess.check_output(["docker", "context", "show"], text=True).strip()
    with TemporaryDirectory(prefix="scout-docker-") as directory:
        root = Path(directory)
        if context != "default":
            # Push only reads context metadata and any TLS material for the selected daemon.
            (root / "contexts").symlink_to(original / "contexts", target_is_directory=True)
        path = root / "config.json"
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as config:
            json.dump({"currentContext": context, "auths": {registry: {"auth": token}}}, config)
        env = {**os.environ, "DOCKER_CONFIG": directory}
        env.pop("DOCKER_AUTH_CONFIG", None)
        if env.get("DOCKER_TLS_VERIFY") or env.get("DOCKER_TLS"):
            env.setdefault("DOCKER_CERT_PATH", str(original))
        yield env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default="blueprint")
    parser.add_argument("--stack", default="blueprint-scout-pilot")
    parser.add_argument(
        "--model",
        default="us.amazon.nova-2-lite-v1:0",
        help="A tool-capable Bedrock inference profile available from Ohio",
    )
    parser.add_argument("--weather-agent", default="Foodies/1.0 (NYC mobile vending pilot)")
    parser.add_argument(
        "--preflight",
        action="store_true",
        help="Verify identity, model tool use and networking without deploying.",
    )
    args = parser.parse_args()
    cli = [
        os.environ.get("SCOUT_AWS_CLI", "aws"),
        "--profile",
        args.profile,
        "--region",
        REGION,
        "--no-cli-pager",
    ]

    def query(*command):
        return json.loads(subprocess.check_output([*cli, *command, "--output", "json"], text=True))

    def deploy(name, template, parameters=()):
        existing = subprocess.run(
            [*cli, "cloudformation", "describe-stacks", "--stack-name", name, "--output", "json"],
            capture_output=True,
            text=True,
            check=False,
        )
        if existing.returncode == 0:
            stack = json.loads(existing.stdout)["Stacks"][0]
            waiters = {
                "CREATE_IN_PROGRESS": "stack-create-complete",
                "UPDATE_IN_PROGRESS": "stack-update-complete",
                "UPDATE_COMPLETE_CLEANUP_IN_PROGRESS": "stack-update-complete",
            }
            while True:
                if not any(
                    t["Key"] == "Application" and t["Value"] == APP for t in stack.get("Tags", [])
                ):
                    raise SystemExit(
                        f"Stack {name} already exists without the pilot ownership tag. Choose another --stack name."
                    )
                status = stack["StackStatus"]
                waiter = waiters.get(status)
                if not waiter:
                    break
                print(f"Waiting for {name} to finish {status}.", flush=True)
                subprocess.run(
                    [*cli, "cloudformation", "wait", waiter, "--stack-name", stack["StackId"]], check=True
                )
                stack = query("cloudformation", "describe-stacks", "--stack-name", name)["Stacks"][0]
        elif "does not exist" not in existing.stderr:
            raise SystemExit(existing.stderr.strip())
        command = [
            *cli,
            "cloudformation",
            "deploy",
            "--template-file",
            str(ROOT / "infra" / template),
            "--stack-name",
            name,
            "--tags",
            "Application=" + APP,
            "--no-fail-on-empty-changeset",
        ]
        if parameters:
            command += ["--capabilities", "CAPABILITY_IAM", "--parameter-overrides", *parameters]
        subprocess.run(command, check=True)
        data = query("cloudformation", "describe-stacks", "--stack-name", name)["Stacks"][0]
        return {item["OutputKey"]: item["OutputValue"] for item in data["Outputs"]}

    caller = query("sts", "get-caller-identity")
    print(f"Using {args.profile} in AWS account {caller['Account']} ({REGION}).", flush=True)
    profile = query(
        "bedrock", "get-inference-profile", "--inference-profile-identifier", args.model
    )
    arns = [profile["inferenceProfileArn"], *(m["modelArn"] for m in profile["models"])]
    tool = {
        "toolSpec": {
            "name": "check",
            "description": "Confirm the pilot tool connection.",
            "inputSchema": {
                "json": {"type": "object", "properties": {}, "additionalProperties": False}
            },
        }
    }
    result = query(
        "bedrock-runtime",
        "converse",
        "--model-id",
        args.model,
        "--messages",
        json.dumps([{"role": "user", "content": [{"text": "Call the check tool once."}]}]),
        "--tool-config",
        json.dumps({"tools": [tool]}),
        "--inference-config",
        json.dumps({"maxTokens": 128}),
    )
    if not any(
        b.get("toolUse", {}).get("name") == "check" for b in result["output"]["message"]["content"]
    ):
        raise SystemExit(
            "Bedrock did not return the requested tool call. Check model access or choose another --model."
        )
    prefix_lists = query(
        "ec2",
        "describe-managed-prefix-lists",
        "--filters",
        "Name=prefix-list-name,Values=com.amazonaws.global.cloudfront.origin-facing",
    )["PrefixLists"]
    if len(prefix_lists) != 1:
        raise SystemExit("CloudFront's origin-facing prefix list could not be resolved in Ohio.")
    print("Bedrock tool call succeeded. CloudFront network prefix list resolved.", flush=True)
    if args.preflight:
        return

    # Finish the local container build before creating billed infrastructure.
    tag = datetime.now(UTC).strftime("pilot-%Y%m%d%H%M%S%f")
    image = f"foodies:{tag}"
    subprocess.run(
        ["docker", "build", "--platform", "linux/amd64", "-t", image, "."], cwd=ROOT, check=True
    )
    network = deploy(args.stack + "-network", "phone-network.yml")
    uri = network["RepositoryUri"]
    registry = uri.split("/", 1)[0]
    remote_image = uri + ":" + tag
    subprocess.run(["docker", "tag", image, remote_image], check=True)
    authorization = query("ecr", "get-authorization-token")["authorizationData"]
    token = next(
        (entry["authorizationToken"] for entry in authorization
         if entry["proxyEndpoint"].removeprefix("https://").rstrip("/") == registry),
        None,
    )
    if not token:
        raise SystemExit("ECR did not return credentials for the image registry.")
    with registry_config(registry, token) as env:
        subprocess.run(["docker", "push", remote_image], check=True, env=env)
    digest = query(
        "ecr",
        "describe-images",
        "--repository-name",
        network["RepositoryName"],
        "--image-ids",
        "imageTag=" + tag,
    )["imageDetails"][0]["imageDigest"]
    outputs = deploy(
        args.stack,
        "scout.yml",
        [
            "AccessMode=cloudfront",
            "Vpc=" + network["Vpc"],
            "PublicSubnets=" + network["PublicSubnets"],
            "PrivateSubnets=" + network["PrivateSubnets"],
            "CloudFrontPrefixListId=" + prefix_lists[0]["PrefixListId"],
            "Image=" + uri + "@" + digest,
            "RepositoryArn=" + network["RepositoryArn"],
            "BedrockModelId=" + args.model,
            "BedrockResources=" + ",".join(arns),
            "WeatherUserAgent=" + args.weather_agent,
        ],
    )
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/publish_foodies.py"),
            args.stack,
            "--profile",
            args.profile,
        ],
        check=True,
    )
    print("Foodies desktop site " + outputs["PhoneUrl"], flush=True)
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/prepare_foodies_demo.py"),
            args.stack,
            "--profile",
            args.profile,
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
