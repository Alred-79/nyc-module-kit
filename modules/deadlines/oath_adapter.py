"""Trusted-host boundary for OATH rows. Never run with a secret inside E2B."""
from datetime import date, datetime
import hashlib
import hmac
import re


def key_hash(ticket_number, secret):
    if not isinstance(ticket_number, str) or not ticket_number.strip():
        raise ValueError("ticket number required")
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("HMAC secret must be at least 32 bytes")
    digest = hmac.new(secret, ticket_number.strip().upper().encode(), hashlib.sha256).hexdigest()
    return "hmac-sha256:" + digest


def sanitize_oath_rows(raw_rows, *, allowed_ticket_numbers, secret):
    """Allowlist consented keys and emit only fields safe for verification.

    Caller must authenticate consent and fetch official rows. Raw input is never
    serialized or passed to an E2B job. A failed fetch must not call this function.
    """
    if not isinstance(raw_rows, list) or not isinstance(allowed_ticket_numbers, (list, tuple, set)):
        raise ValueError("rows and consented ticket list required")
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("HMAC secret must be at least 32 bytes")
    if any(not isinstance(number, str) or not number.strip() for number in allowed_ticket_numbers):
        raise ValueError("consented ticket numbers must be nonempty strings")
    allowed = {number.strip().upper() for number in allowed_ticket_numbers}
    result = []
    for row in raw_rows:
        if not isinstance(row, dict):
            continue
        number = row.get("ticket_number")
        if not isinstance(number, str) or number.strip().upper() not in allowed:
            continue
        hearing_date = row.get("hearing_date")
        if not isinstance(hearing_date, str):
            continue
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?)?", hearing_date):
            continue
        try:
            day = (datetime.fromisoformat(hearing_date).date() if "T" in hearing_date
                   else date.fromisoformat(hearing_date)).isoformat()
        except ValueError:
            continue
        # A separate keyed digest is an opaque source reference, not the public
        # dataset's raw row identifier (which is the personal ticket number).
        version = "|".join((number.strip().upper(), hearing_date,
                            str(row.get("hearing_status", "")), str(row.get("hearing_result", ""))))
        reference = hmac.new(secret, b"oath-row:" + version.encode(), hashlib.sha256).hexdigest()
        result.append({"key_hash": key_hash(number, secret), "hearing_date": day,
                       "row_ref": reference})
    return result
