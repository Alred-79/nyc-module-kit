"""Stamped facts and the one reply shape every module function returns."""
from . import snapshots

UNKNOWN = "UNKNOWN"


def fact(kind, place, value, snapshot, valid_from=None, valid_to=None):
    return {
        "kind": kind,
        "place": place,
        "value": value,
        "source": snapshot["source"],
        "valid_from": valid_from,
        "valid_to": valid_to,
        "known_at": snapshot["first_seen"],
        "fetched_at": snapshot["fetched_at"],
        "raw_hash": snapshot["raw_hash"],
    }


def reply(answer, reason, evidence, as_of=None):
    """An answer without evidence is reported as UNKNOWN."""
    if answer is None or not evidence:
        answer = UNKNOWN
    return {
        "answer": answer,
        "reason": reason,
        "as_of": as_of or snapshots.now(),
        "evidence": evidence,
    }
