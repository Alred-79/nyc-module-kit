"""Host-configured path from owned facts to an E2B PDF stored in S3."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from uuid import uuid4
import json
import subprocess
import sys

from packets import packet_lines


def validate_pdf_bytes(pdf):
    """Parse the completed artifact before it enters persistent storage."""
    try:
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("pdf_validator.py"))],
            input=pdf, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=5, check=False,
        )
        if result.returncode:
            raise ValueError("PDF validation failed")
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        raise ValueError("E2B renderer returned an unreadable PDF") from exc


class PacketPipeline:
    """Callbacks are installed by the trusted host, never exposed as tools.

    resolve_facts must authenticate ownership and consent, then look up facts
    from the host's store. It must not trust source URLs or consent markers in
    the caller's `facts` argument. render_pdf runs the validated lines in E2B;
    store_pdf writes bytes to a user-scoped S3 key and returns an opaque ref.
    """

    def __init__(self, *, resolve_facts, render_pdf, store_pdf, clock=None,
                 validate_pdf=validate_pdf_bytes):
        for callback in (resolve_facts, render_pdf, store_pdf, validate_pdf):
            if not callable(callback):
                raise ValueError("trusted packet callbacks required")
        self.resolve_facts = resolve_facts
        self.render_pdf = render_pdf
        self.store_pdf = store_pdf
        self.validate_pdf = validate_pdf
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def render_packet(self, kind, facts, *, user_id, lang="en", goal_id=None):
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("authenticated user required")
        if goal_id is not None and (not isinstance(goal_id, str) or not goal_id.strip()):
            raise ValueError("goal_id must be a nonempty identifier")
        now = self.clock()
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("clock must be timezone-aware")
        if (not isinstance(facts, list) or not facts or len(facts) > 50 or
            any(not isinstance(ref, str) or not ref.startswith("fact:") or len(ref) > 128
                for ref in facts)):
            raise ValueError("fact references required")
        # Caller objects are identifiers only. Resolver returns canonical
        # owned facts; no caller-supplied URL or consent flag reaches rendering.
        canonical = self.resolve_facts(user_id, facts)
        lines = packet_lines(kind, canonical, lang=lang)
        rendered = self.render_pdf(kind, lines)
        if not isinstance(rendered, dict) or not isinstance(rendered.get("pdf"), bytes):
            raise ValueError("E2B renderer returned no PDF")
        if not isinstance(rendered.get("sandbox_run_id"), str) or not rendered["sandbox_run_id"].strip():
            raise ValueError("E2B run receipt required")
        pdf = rendered["pdf"]
        if not pdf.startswith(b"%PDF-") or not pdf.rstrip().endswith(b"%%EOF") or len(pdf) > 5_000_000:
            raise ValueError("E2B renderer returned invalid PDF")
        self.validate_pdf(pdf)
        digest = "sha256:" + sha256(pdf).hexdigest()
        packet_id = str(uuid4())
        storage_ref = self.store_pdf(user_id, packet_id, pdf, digest)
        if not isinstance(storage_ref, str) or not storage_ref.startswith("packet:"):
            raise ValueError("store returned no opaque packet reference")
        timestamp = now.isoformat()
        preview = "Hearing checklist PDF" if kind == "hearing_checklist" else "Heat reading log PDF"
        payload = {"kind": kind, "packet_id": packet_id, "fact_count": len(canonical)}
        bound = {"user_id": user_id, "goal_id": goal_id, "payload": payload,
                 "preview": preview, "storage_ref": storage_ref, "pdf_hash": digest}
        plan_hash = "sha256:" + sha256(json.dumps(bound, sort_keys=True).encode()).hexdigest()
        return {"action_id": str(uuid4()), "plan_hash": plan_hash, "user_id": user_id,
                "goal_id": goal_id, "tier": "L", "type": "packet.render", "payload": payload,
                "preview": preview, "status": "executed", "ttl": None, "undo_of": None,
                "receipt": {"packet_id": packet_id, "storage_ref": storage_ref,
                            "mime_type": "application/pdf", "sha256": digest,
                            "sandbox_run_id": rendered.get("sandbox_run_id"),
                            "stored_at": timestamp}}
