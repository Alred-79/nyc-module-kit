"""Fresh, internet-disabled E2B packet job boundary for fixed module code."""
from datetime import datetime, timezone
from uuid import uuid4
import hashlib


TEMPLATE = "nyc-pdf"


def run_packet_code(code, *, log, sandbox_factory=None, input_hashes=()):
    """Run fixed, module-authored packet code with a 60-second sandbox limit.

    The host keeps its E2B API key; no keys, environment variables or raw
    identifying fields enter the job. The pinned template must be built first.
    """
    if not isinstance(code, str) or not code.strip() or not callable(log):
        raise ValueError("fixed code and lifecycle logger required")
    if not isinstance(input_hashes, (tuple, list)) or any(
        not isinstance(item, str) or not item.startswith("sha256:") for item in input_hashes
    ):
        raise ValueError("input hashes must be sha256 references")
    if sandbox_factory is None:
        from e2b_code_interpreter import Sandbox
        sandbox_factory = Sandbox.create

    created_at = datetime.now(timezone.utc)
    job_id = str(uuid4())
    try:
        sandbox = sandbox_factory(template=TEMPLATE, allow_internet_access=False,
                                  network={"allow_public_traffic": False}, timeout=60)
    except Exception:
        finished = datetime.now(timezone.utc)
        log({"job_id": job_id, "module": "deadlines", "template": TEMPLATE,
             "sandbox_id": None, "created_at": created_at.isoformat(),
             "killed_at": None, "seconds": (finished - created_at).total_seconds(),
             "internet": False, "input_hashes": list(input_hashes) +
             ["sha256:" + hashlib.sha256(code.encode()).hexdigest()],
             "output_hashes": [], "exit": "create_failed", "est_cost": None})
        raise
    result = None
    exit_state = "failed"
    job_error = None
    killed_at = None
    kill_error = None
    try:
        result = sandbox.run_code(code, timeout=45)
        if getattr(result, "error", None):
            raise RuntimeError("isolated packet job failed")
        exit_state = "success"
        return result
    except BaseException as exc:
        job_error = exc
        raise
    finally:
        try:
            sandbox.kill()
            killed_at = datetime.now(timezone.utc)
        except Exception as exc:
            kill_error = exc
            exit_state = "kill_failed"
        finished = datetime.now(timezone.utc)
        log({"job_id": job_id, "module": "deadlines", "template": TEMPLATE,
             "sandbox_id": getattr(sandbox, "sandbox_id", None),
             "created_at": created_at.isoformat(),
             "killed_at": killed_at.isoformat() if killed_at else None,
             "seconds": (finished - created_at).total_seconds(),
             "internet": False, "input_hashes": list(input_hashes) +
             ["sha256:" + hashlib.sha256(code.encode()).hexdigest()],
             "output_hashes": [], "exit": exit_state, "est_cost": None})
        if kill_error is not None and job_error is None:
            raise RuntimeError("sandbox kill failed") from kill_error
