"""Module entry point loaded by the shared FastAPI host (plan/SHARED.md §5.2).

Keep top-level imports to the Python standard library and foundation/ only so
CI can import this file with no installed packages and no API keys.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any
import uuid

try:
    from .cards_render import (
        approval_text_fallback,
        hearing_text_fallback,
        mask_summons_number,
        redact_third_party_names,
    )
    from .ledger import DEFAULT_LEDGER
    from .packets import render_packet
    from .playbooks import deadlines_for, run_playbook
    from .verify_summons import verify_summons
except ImportError:
    from cards_render import (
        approval_text_fallback,
        hearing_text_fallback,
        mask_summons_number,
        redact_third_party_names,
    )
    from ledger import DEFAULT_LEDGER
    from packets import render_packet
    from playbooks import deadlines_for, run_playbook
    from verify_summons import verify_summons


# ---- Exposed tool functions (names fixed in plan/SHARED.md §7) ----

def propose_action(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return DEFAULT_LEDGER.propose_action(*args, **kwargs)


def list_pending_approvals(
    user_id: str,
    *,
    include_card_meta: bool = False,
) -> list[dict[str, Any]] | dict[str, Any]:
    return DEFAULT_LEDGER.list_pending_approvals(user_id, include_card_meta=include_card_meta)


def decide(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Web app shell only; never exposed to models or MCP."""
    return DEFAULT_LEDGER.decide(*args, **kwargs)


def card_decide(
    action_id: str,
    choice: str,
    *,
    card_nonce: str,
    user_id: str | None = None,
) -> dict[str, Any]:
    """MCP App card-only decision endpoint using one-time nonce verification."""
    return DEFAULT_LEDGER.card_decide(
        action_id,
        choice,
        card_nonce=card_nonce,
        user_id=user_id,
    )


def create_grant(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Web app shell only; never exposed to models or MCP."""
    return DEFAULT_LEDGER.create_grant(*args, **kwargs)


def list_grants(user_id: str) -> list[dict[str, Any]]:
    return DEFAULT_LEDGER.list_grants(user_id)


def revoke_grant(grant_id: str, *, user_id: str | None = None) -> dict[str, Any]:
    return DEFAULT_LEDGER.revoke_grant(grant_id, user_id=user_id)


def pause_autonomy(user_id: str, paused: bool) -> dict[str, Any]:
    return DEFAULT_LEDGER.pause_autonomy(user_id, paused)


def undo(action_id: str, *, user_id: str) -> dict[str, Any]:
    return DEFAULT_LEDGER.undo(action_id, user_id=user_id)


# ---- Event handlers (topics fixed in plan/SHARED.md §8) ----

def on_goal_match(payload: dict[str, Any]) -> None:
    """Handle a matched OATH row from Home & Housing's matcher (TODO)."""
    return None


def _parse_sane_hearing_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = date.fromisoformat(value.strip()[:10])
    except ValueError:
        return None
    if parsed.year < 2000 or parsed.year > date.today().year + 3:
        return None
    return parsed


def on_report_verified(
    payload: dict[str, Any],
    *,
    ledger_instance: Any = None,
) -> dict[str, Any] | None:
    """Propose a Tier-A hearing reminder when a summons report with a sane hearing_date is verified."""
    if not isinstance(payload, dict) or payload.get("kind") != "summons":
        return None
    user_id = payload.get("user_id")
    if not isinstance(user_id, str) or not user_id.strip():
        return None

    claim = payload.get("claim") if isinstance(payload.get("claim"), dict) else {}
    raw_hearing_date = payload.get("hearing_date") or claim.get("hearing_date")
    parsed_date = _parse_sane_hearing_date(raw_hearing_date)
    if parsed_date is None:
        return None

    subject_key = payload.get("subject_key") if isinstance(payload.get("subject_key"), dict) else {}
    raw_summons = (
        payload.get("summons_number")
        or claim.get("summons_number")
        or (subject_key.get("value") if subject_key.get("type") in ("summons", "summons_number") else None)
    )
    masked_summons = mask_summons_number(None if raw_summons is None else str(raw_summons))
    hearing_iso = parsed_date.isoformat()
    prep_by = (parsed_date - timedelta(days=7)).isoformat()
    scope = payload.get("scope") or {"kind": "calendar", "id": "hearings"}

    action_payload: dict[str, Any] = redact_third_party_names(
        {
            "kind": "hearing_reminder",
            "hearing_on": hearing_iso,
            "due_on": hearing_iso,
            "prep_by": prep_by,
            "summons_masked": masked_summons,
            "report_id": payload.get("report_id"),
            "verification_id": payload.get("verification_id"),
        }
    )
    if parsed_date >= date.today():
        action_payload["event_start"] = f"{hearing_iso}T09:00:00Z"

    preview = (
        f"Add OATH hearing reminder for summons {masked_summons} on {hearing_iso} "
        "(unofficial summary of public records)"
    )
    target_ledger = ledger_instance if ledger_instance is not None else DEFAULT_LEDGER
    return target_ledger.propose_action(
        user_id,
        type="calendar.create_event",
        tier="A",
        payload=action_payload,
        preview=preview,
        goal_id=payload.get("goal_id"),
        scope=scope,
    )


def on_report_contradicted(
    payload: dict[str, Any],
    *,
    ledger_instance: Any = None,
) -> dict[str, Any]:
    """Surface a disagreement card when OATH disagrees with a report (never proposes/executes)."""
    safe_payload = redact_third_party_names(payload if isinstance(payload, dict) else {})
    claim = safe_payload.get("claim") if isinstance(safe_payload.get("claim"), dict) else {}
    subject_key = safe_payload.get("subject_key") if isinstance(safe_payload.get("subject_key"), dict) else {}
    raw_summons = (
        safe_payload.get("summons_number")
        or claim.get("summons_number")
        or (subject_key.get("value") if subject_key.get("type") in ("summons", "summons_number") else None)
    )
    masked_summons = mask_summons_number(None if raw_summons is None else str(raw_summons))
    ts = datetime.now(timezone.utc)
    card_id = f"crd_{uuid.uuid4().hex[:12]}"
    report_id = safe_payload.get("report_id")

    title = (
        f"OATH disagreed on summons {masked_summons} (unofficial summary of public records)"
        if raw_summons
        else "OATH disagreed with report (unofficial summary of public records)"
    )
    facts_raw = safe_payload.get("facts") or safe_payload.get("sources") or []
    facts_clean = redact_third_party_names(facts_raw) if isinstance(facts_raw, list) else []

    card: dict[str, Any] = {
        "card_id": card_id,
        "user_id": str(safe_payload.get("user_id") or "unknown"),
        "kind": "report",
        "title": title,
        "why_mine": (
            "OATH Hearings Division record disagreed with the submitted report "
            "(unofficial summary of public records)."
        ),
        "facts": facts_clean,
        "action_ids": [],
        "priority": 1,
        "created_at": ts.isoformat().replace("+00:00", "Z"),
        "dedupe_key": f"report:{report_id or card_id}",
    }
    if report_id is not None:
        card["report_id"] = report_id
    if safe_payload.get("verification_id") is not None:
        card["verification_id"] = safe_payload["verification_id"]

    target_ledger = ledger_instance if ledger_instance is not None else DEFAULT_LEDGER
    return target_ledger.emit_event("card.ready", card, now=ts)


handlers = {
    "goal.match": on_goal_match,
    "report.verified": on_report_verified,
    "report.contradicted": on_report_contradicted,
}

# ---- Scheduled jobs ----

jobs = [
    {
        "name": "deadlines.expire_approvals",
        "every": "5m",
        "run": DEFAULT_LEDGER.expire_stale,
    }
]


def build_router(
    ledger_instance: Any = None,
    *,
    auth_dependency: Any = None,
) -> Any:
    """Build the FastAPI APIRouter lazily using authenticated session identities."""
    try:
        from fastapi import APIRouter, Depends, HTTPException, Request
    except ImportError:
        return None

    target_ledger = ledger_instance if ledger_instance is not None else DEFAULT_LEDGER
    api = APIRouter()

    def _default_session_user(request: Request) -> str:
        state = getattr(request, "state", None)
        uid = getattr(state, "user_id", None) if state is not None else None
        if not uid and state is not None:
            user_obj = getattr(state, "user", None)
            if isinstance(user_obj, dict):
                uid = user_obj.get("user_id")
            elif user_obj is not None:
                uid = getattr(user_obj, "user_id", None)
        if not uid and state is not None:
            session_obj = getattr(state, "session", None)
            if isinstance(session_obj, dict):
                uid = session_obj.get("user_id")
            elif session_obj is not None:
                uid = getattr(session_obj, "user_id", None)
        if not isinstance(uid, str) or not uid.strip():
            raise HTTPException(status_code=401, detail="Authenticated session required")
        return uid.strip()

    resolved_auth = auth_dependency if auth_dependency is not None else _default_session_user

    def _require_session_user(session_user_id: Any) -> str:
        if not isinstance(session_user_id, str) or not session_user_id.strip():
            raise HTTPException(status_code=401, detail="Authenticated session required")
        return session_user_id.strip()

    def _reject_spoofed_user_id(body: dict[str, Any], session_user_id: str) -> None:
        if isinstance(body, dict) and "user_id" in body and body["user_id"] is not None:
            supplied = str(body["user_id"]).strip()
            if supplied and supplied != session_user_id:
                raise HTTPException(
                    status_code=403,
                    detail="Caller-supplied user_id does not match authenticated session",
                )

    def _raise_http(exc: Exception) -> None:
        if isinstance(exc, KeyError):
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        if isinstance(exc, PermissionError):
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if isinstance(exc, TimeoutError):
            raise HTTPException(status_code=410, detail=str(exc)) from exc
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        raise exc

    @api.get("/approvals")
    def get_approvals(
        include_card_meta: bool = False,
        session_user_id: str = Depends(resolved_auth),
    ) -> Any:
        uid = _require_session_user(session_user_id)
        return target_ledger.list_pending_approvals(uid, include_card_meta=include_card_meta)

    @api.post("/approvals/{action_id}/decide")
    def post_decide(
        action_id: str,
        body: dict[str, Any],
        session_user_id: str = Depends(resolved_auth),
    ) -> dict[str, Any]:
        uid = _require_session_user(session_user_id)
        _reject_spoofed_user_id(body, uid)
        try:
            return target_ledger.decide(
                action_id,
                str(body.get("choice", "")),
                plan_hash=str(body.get("plan_hash", "")),
                user_id=uid,
                edits=body.get("edits"),
            )
        except Exception as exc:
            _raise_http(exc)
            raise

    @api.post("/approvals/{action_id}/undo")
    def post_undo(
        action_id: str,
        session_user_id: str = Depends(resolved_auth),
    ) -> dict[str, Any]:
        uid = _require_session_user(session_user_id)
        try:
            return target_ledger.undo(action_id, user_id=uid)
        except Exception as exc:
            _raise_http(exc)
            raise

    @api.get("/grants")
    def get_grants(session_user_id: str = Depends(resolved_auth)) -> list[dict[str, Any]]:
        uid = _require_session_user(session_user_id)
        return target_ledger.list_grants(uid)

    @api.post("/grants")
    def post_grant(
        body: dict[str, Any],
        session_user_id: str = Depends(resolved_auth),
    ) -> dict[str, Any]:
        uid = _require_session_user(session_user_id)
        _reject_spoofed_user_id(body, uid)
        try:
            return target_ledger.create_grant(
                uid,
                str(body.get("action_type", "")),
                dict(body.get("scope") or {}),
                limits=body.get("limits"),
                expires_at=body.get("expires_at"),
                tier=str(body.get("tier", "A")),
                created_via="web_app",
            )
        except Exception as exc:
            _raise_http(exc)
            raise

    @api.post("/grants/{grant_id}/revoke")
    def post_revoke_grant(
        grant_id: str,
        session_user_id: str = Depends(resolved_auth),
    ) -> dict[str, Any]:
        uid = _require_session_user(session_user_id)
        try:
            return target_ledger.revoke_grant(grant_id, user_id=uid)
        except Exception as exc:
            _raise_http(exc)
            raise

    @api.post("/autonomy/pause")
    def post_pause_autonomy(
        body: dict[str, Any],
        session_user_id: str = Depends(resolved_auth),
    ) -> dict[str, Any]:
        uid = _require_session_user(session_user_id)
        _reject_spoofed_user_id(body, uid)
        try:
            return target_ledger.pause_autonomy(
                uid,
                bool(body.get("paused", True)),
                via="web_app",
            )
        except Exception as exc:
            _raise_http(exc)
            raise

    return api


# Optional FastAPI router and MCP App cards (plan/SHARED.md §5.2)
router = build_router()
cards: dict[str, dict[str, Any]] = {
    "approval": {
        "html": "cards/approval.html",
        "tool": "list_pending_approvals",
        "fallback": approval_text_fallback,
    },
    "hearing": {
        "html": "cards/hearing.html",
        "tool": "deadlines_for",
        "fallback": hearing_text_fallback,
    },
}

__all__ = [
    "router",
    "build_router",
    "handlers",
    "jobs",
    "cards",
    "verify_summons",
    "run_playbook",
    "deadlines_for",
    "render_packet",
    "propose_action",
    "list_pending_approvals",
    "decide",
    "card_decide",
    "create_grant",
    "list_grants",
    "revoke_grant",
    "pause_autonomy",
    "undo",
]
