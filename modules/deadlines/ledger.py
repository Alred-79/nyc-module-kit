"""Offline approval ledger with a simulated reminder executor.

The host must restrict decide/create_grant/resume to its authenticated web UI.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
from threading import RLock
from uuid import uuid4
from zoneinfo import ZoneInfo


NYC = ZoneInfo("America/New_York")


def utcnow():
    return datetime.now(timezone.utc)


class Ledger:
    """Process-local stub; the host must authenticate users before calling it.

    Only the built-in simulated reminder can execute. Never expose decide to MCP.
    """

    def __init__(self, clock=utcnow):
        self.clock = clock
        self._actions = {}
        self._grants = {}
        self._paused_users = set()
        self.autonomy_enabled = True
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
                       goal_id=None, plan_id=None, undo_of=None, ttl_seconds=900,
                       proposed_by="module"):
        if not user_id or type != "hearing_reminder" or tier != "A":
            raise ValueError("offline stub supports only tier A hearing_reminder")
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 0 < ttl_seconds <= 900:
            raise ValueError("TTL must be 1..900 seconds")
        if not isinstance(payload, dict) or not isinstance(preview, str) or not preview.strip():
            raise ValueError("payload and a nonempty preview are required")
        if undo_of is not None:
            raise ValueError("undo is not implemented in this milestone")
        if proposed_by not in {"module", "outside_ai"}:
            raise ValueError("unknown proposer")
        with self._lock:
            action = dict(action_id=str(uuid4()), user_id=user_id, type=type, tier=tier,
                          payload=deepcopy(payload), preview=preview, goal_id=goal_id,
                          plan_id=plan_id, undo_of=None, status="proposed",
                          proposed_by=proposed_by,
                          ttl=(self.clock() + timedelta(seconds=ttl_seconds)).isoformat())
            action["plan_hash"] = self._hash(action)
            self._actions[action["action_id"]] = action
            grant = self._covering_grant(action)
            if grant is not None:
                self._execute(action, "grant:" + grant["grant_id"])
                action["grant_id"] = grant["grant_id"]
                grant["uses"] += 1
            return deepcopy(action)

    def create_grant(self, user_id, action_type, scope, limits, expires_at):
        """Web-shell-only entry point; the host authenticates the person."""
        expiry = datetime.fromisoformat(expires_at)
        if expiry.tzinfo is None or not self.clock() < expiry <= self.clock() + timedelta(days=30):
            raise ValueError("grant expiry must be within 30 days")
        if action_type != "hearing_reminder" or not isinstance(scope, dict):
            raise ValueError("unsupported grant")
        if scope.get("kind") not in {"calendar", "goal", "building"} or not scope.get("id"):
            raise ValueError("grant needs a narrow scope")
        max_per_day = limits.get("max_per_day") if isinstance(limits, dict) else None
        if isinstance(max_per_day, bool) or not isinstance(max_per_day, int) or not 1 <= max_per_day <= 3:
            raise ValueError("max_per_day must be 1..3")
        with self._lock:
            grant = dict(grant_id=str(uuid4()), user_id=user_id, action_type=action_type,
                         tier="A", scope=deepcopy(scope), limits=deepcopy(limits),
                         expires_at=expires_at, created_at=self.clock().isoformat(),
                         created_via="web_app", uses=0)
            self._grants[grant["grant_id"]] = grant
            return deepcopy(grant)

    def list_grants(self, user_id):
        with self._lock:
            return deepcopy([g for g in self._grants.values() if g["user_id"] == user_id])

    def revoke_grant(self, grant_id, *, user_id):
        with self._lock:
            grant = self._grants[grant_id]
            if grant["user_id"] != user_id:
                raise PermissionError("grant belongs to another user")
            grant.setdefault("revoked_at", self.clock().isoformat())
            return deepcopy(grant)

    def pause_autonomy(self, user_id, paused=True):
        with self._lock:
            if paused:
                self._paused_users.add(user_id)
            else:
                self._paused_users.discard(user_id)
            return {"paused": user_id in self._paused_users}

    def _covering_grant(self, action):
        if not self.autonomy_enabled or action["user_id"] in self._paused_users or action["proposed_by"] == "outside_ai":
            return None
        today = self.clock().astimezone(NYC).date()
        automatic = [a for a in self._actions.values() if a["user_id"] == action["user_id"]
                     and a.get("decided_by", "").startswith("grant:")
                     and datetime.fromisoformat(a["approved_at"]).astimezone(NYC).date() == today]
        if len(automatic) >= 10:
            return None
        for grant in self._grants.values():
            if grant["user_id"] != action["user_id"] or grant["action_type"] != action["type"]:
                continue
            if grant.get("revoked_at") or grant.get("paused_at") or datetime.fromisoformat(grant["expires_at"]) <= self.clock():
                continue
            scope = grant["scope"]
            if scope["kind"] == "goal" and scope["id"] != action["goal_id"]:
                continue
            if scope["kind"] == "calendar" and scope["id"] != action["payload"].get("calendar_id"):
                continue
            if scope["kind"] == "building" and scope["id"] != action["payload"].get("bbl"):
                continue
            used_today = sum(a.get("grant_id") == grant["grant_id"] and
                             datetime.fromisoformat(a["approved_at"]).astimezone(NYC).date() == today
                             for a in automatic)
            if used_today < grant["limits"]["max_per_day"]:
                return grant
        return None

    def _execute(self, action, decided_by):
        action["approved_at"] = self.clock().isoformat()
        action["decided_by"] = decided_by
        action["status"] = "executed"
        action["receipt"] = {"id": action["action_id"], "simulated": True,
                             "executed_at": action["approved_at"]}
        action["undo_until"] = (self.clock() + timedelta(hours=24)).isoformat()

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
                self._execute(action, "person")
            return deepcopy(action)

    def undo(self, action_id, *, user_id):
        with self._lock:
            action = self._actions[action_id]
            if action["user_id"] != user_id:
                raise PermissionError("action belongs to another user")
            if action["status"] == "undone":
                return deepcopy(action)
            if action["status"] != "executed" or self.clock() >= datetime.fromisoformat(action["undo_until"]):
                raise ValueError("undo unavailable")
            action["status"] = "undone"
            action["receipt"]["undone_at"] = self.clock().isoformat()
            grant_id = action.get("grant_id")
            if grant_id:
                recent = [a for a in self._actions.values() if a.get("grant_id") == grant_id
                          and a["status"] == "undone" and
                          self.clock() - datetime.fromisoformat(a["receipt"]["undone_at"]) <= timedelta(days=7)]
                if len(recent) >= 2:
                    self._grants[grant_id]["paused_at"] = self.clock().isoformat()
            return deepcopy(action)
