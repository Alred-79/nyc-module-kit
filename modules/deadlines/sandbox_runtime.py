"""Fresh, internet-disabled E2B packet job boundary for fixed module code."""
from datetime import datetime, timezone
from uuid import uuid4
import hashlib


TEMPLATE = "nyc-pdf"


def run_packet_code(code, *, log, sandbox_factory=None, input_hashes=(),
                    input_files=None, output_path=None):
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
    input_files = {} if input_files is None else input_files
    if (not isinstance(input_files, dict) or len(input_files) > 4 or
        any(not isinstance(path, str) or not path.startswith("/tmp/deadlines_") or
            "/" in path[len("/tmp/"):] or not isinstance(data, bytes) or len(data) > 100_000
            for path, data in input_files.items())):
        raise ValueError("bounded module input files required")
    if output_path is not None and output_path != "/tmp/deadlines_packet.pdf":
        raise ValueError("fixed packet output path required")
    input_hashes = list(input_hashes) + [
        "sha256:" + hashlib.sha256(data).hexdigest() for data in input_files.values()]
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
    output_hashes = []
    try:
        for path, data in input_files.items():
            sandbox.files.write(path, data)
        result = sandbox.run_code(code, timeout=45)
        if getattr(result, "error", None):
            raise RuntimeError("isolated packet job failed")
        if output_path is not None:
            info = sandbox.files.get_info(output_path)
            if not isinstance(info.size, int) or not 1 <= info.size <= 5_000_000:
                raise ValueError("packet output exceeds bounds")
            pdf = bytes(sandbox.files.read(output_path, format="bytes"))
            if len(pdf) != info.size or not pdf.startswith(b"%PDF-") or not pdf.rstrip().endswith(b"%%EOF"):
                raise ValueError("invalid packet output")
            output_hashes = ["sha256:" + hashlib.sha256(pdf).hexdigest()]
            result = {"pdf": pdf, "sandbox_run_id": job_id}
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
             "output_hashes": output_hashes, "exit": exit_state, "est_cost": None})
        if kill_error is not None and job_error is None:
            raise RuntimeError("sandbox kill failed") from kill_error
