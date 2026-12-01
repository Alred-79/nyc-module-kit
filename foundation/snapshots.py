"""Append-only, dated copies of downloaded data.

Many NYC datasets are overwritten in place. Save what you fetched so it can be replayed.
"""
import hashlib
import json
import re
import shutil
import ssl
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER_AGENT = "nyc-module-kit"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch(url, timeout=30):
    if not url.startswith("https://"):
        raise ValueError("only https sources are fetched")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.URLError as problem:
        if not isinstance(problem.reason, ssl.SSLCertVerificationError) or not shutil.which("curl"):
            raise
    # Some Python installs lack a root certificate that city sites use.
    # curl checks against the system's certificate store; verification stays on.
    command = [
        "curl", "--fail", "--silent", "--show-error", "--location",
        "--proto", "=https", "--proto-redir", "=https",
        "--max-time", str(timeout), "--user-agent", USER_AGENT, url,
    ]
    return subprocess.run(command, check=True, capture_output=True).stdout


def save(source_id, url, root="data/snapshots", fetcher=fetch):
    """Download url, store it by content hash and log the fetch.

    Returns (record, body). record["first_seen"] is when this exact content was first saved.
    """
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", source_id):
        raise ValueError(f"source id must be kebab-case: {source_id!r}")
    body = fetcher(url)
    digest = "sha256:" + hashlib.sha256(body).hexdigest()
    folder = Path(root) / source_id
    folder.mkdir(parents=True, exist_ok=True)
    blob = folder / (digest.split(":")[1] + ".bin")
    if not blob.exists():
        blob.write_bytes(body)

    index = folder / "index.jsonl"
    fetched_at = now()
    first_seen = fetched_at
    if index.exists():
        for line in index.read_text(encoding="utf-8").splitlines():
            earlier = json.loads(line)
            if earlier["raw_hash"] == digest:
                first_seen = earlier["fetched_at"]
                break
    record = {
        "source": source_id,
        "url": url,
        "fetched_at": fetched_at,
        "first_seen": first_seen,
        "raw_hash": digest,
        "path": str(blob),
    }
    with index.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    return record, body
