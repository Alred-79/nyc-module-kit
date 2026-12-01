"""Append-only, dated copies of downloaded data.

Many NYC datasets are overwritten in place. Save what you fetched so it can be replayed.
"""
import hashlib
import json
import re
import ssl
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

USER_AGENT = "nyc-module-kit"
# Only these query values are logged, and only in these shapes. Everything else is left
# out, so a key under an unexpected name cannot reach the log. Never put keys in a URL path.
SAFE_PARAMS = {
    "bbl": r"\d{10}",
    "bin": r"\d{7}",
    "$limit": r"\d+",
    "$offset": r"\d+",
    "$order": r"[A-Za-z0-9_:, ]+",
    "$select": r"[A-Za-z0-9_:, ()*]+",
}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _require_https(url):
    if urlsplit(url).scheme != "https":
        raise ValueError("only https sources are fetched, including after redirects")


class _HttpsRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_https(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(_HttpsRedirects)


def fetch(url, timeout=30):
    _require_https(url)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with OPENER.open(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.URLError as problem:
        if isinstance(problem.reason, ssl.SSLCertVerificationError):
            raise RuntimeError(
                "Python could not verify this site's certificate. "
                "See 'Certificate errors' in README.md."
            ) from problem
        raise


def redact(url):
    """The URL as it is safe to log: no user name, and only known-safe query values."""
    parts = urlsplit(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    kept = [
        (name, value) for name, value in pairs
        if name in SAFE_PARAMS and re.fullmatch(SAFE_PARAMS[name], value)
    ]
    query = urlencode(kept, safe="$,:()*")
    if parts.query and (not pairs or len(kept) < len(pairs)):
        query = "&".join(filter(None, [query, "redacted"]))
    host = parts.netloc.rsplit("@", 1)[-1]
    return urlunsplit((parts.scheme, host, parts.path, query, ""))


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
        "url": redact(url),
        "fetched_at": fetched_at,
        "first_seen": first_seen,
        "raw_hash": digest,
        "path": str(blob),
    }
    with index.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    return record, body
