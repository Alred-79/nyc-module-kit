"""Offline approval ledger. No external executors or standing permissions yet."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
from threading import RLock
from uuid import uuid4


def utcnow():
    return datetime.now(timezone.utc)


class Ledger:
    """Process-local stub; the host must authenticate users before calling it.

    Only the built-in simulated reminder can execute. Never expose decide to MCP.
    """

    def __init__(self, clock=utcnow):
        self.clock = clock
        self._actions = {}
        self._lock = RLock()

    @staticmethod
    def _hash(action):
        fields = {key: action[key] for key in (
            "action_id", "user_id", "goal_id", "plan_id", "type", "tier",
            "payload", "preview", "ttl", "undo_of",
        )}
        encoded = json.dumps(fields, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return "sha256:" + hashlib.sha256(encoded.encode()).hexdigest()

    def propose_action(self, user_id, *, type, tier, payload, preview,
                       goal_id=None, plan_id=None, undo_of=None, ttl_seconds=900):
        if not user_id or type != "hearing_reminder" or tier != "A":
            raise ValueError("offline stub supports only tier A hearing_reminder")
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 0 < ttl_seconds <= 900:
            raise ValueError("TTL must be 1..900 seconds")
        if not isinstance(payload, dict) or not isinstance(preview, str) or not preview.strip():
            raise ValueError("payload and a nonempty preview are required")
        if undo_of is not None:
            raise ValueError("undo is not implemented in this milestone")
        with self._lock:
            action = dict(action_id=str(uuid4()), user_id=user_id, type=type, tier=tier,
                          payload=deepcopy(payload), preview=preview, goal_id=goal_id,
                          plan_id=plan_id, undo_of=None, status="proposed",
                          ttl=(self.clock() + timedelta(seconds=ttl_seconds)).isoformat())
            action["plan_hash"] = self._hash(action)
            self._actions[action["action_id"]] = action
            return deepcopy(action)

    def _expire(self, action):
        if action["status"] == "proposed" and self.clock() >= datetime.fromisoformat(action["ttl"]):
            action["status"] = "expired"

    def list_pending_approvals(self, user_id):
        with self._lock:
            for action in self._actions.values():
                self._expire(action)
            return deepcopy([a for a in self._actions.values()
                             if a["user_id"] == user_id and a["status"] == "proposed"])

    def decide(self, action_id, decision, *, plan_hash, user_id, edits=None):
        with self._lock:
            action = self._actions[action_id]
            if action["user_id"] != user_id:
                raise PermissionError("action belongs to another user")
            if plan_hash != action["plan_hash"] or self._hash(action) != plan_hash:
                raise ValueError("preview changed; review the current hash")
            if decision not in {"approve", "reject"} or edits is not None:
                raise ValueError("edits require a new proposal; use approve or reject")
            self._expire(action)
            if action["status"] != "proposed":
                return deepcopy(action)
            action["decided_by"] = "person"
            if decision == "reject":
                action["status"] = "rejected"
            else:
                action["approved_at"] = self.clock().isoformat()
                action["status"] = "executed"
                action["receipt"] = {"id": action_id, "simulated": True,
                                     "executed_at": action["approved_at"]}
            return deepcopy(action)
