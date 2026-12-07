"""E2B jobs (plan/SHARED.md section 5.6): one fresh sandbox per job, internet off, no keys or environment
variables inside, a hard timeout, destroyed after, one log line each. What comes back is data, checked
before use. Only fixed code from this repository runs here, never code a model wrote.

Without E2B_API_KEY nothing is started and SandboxUnavailable says so.
"""
import hashlib
import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .elevator_check import AGREES, CHECK_ID, CONTRADICTED, DISAGREES, SILENT, UNVERIFIABLE, VERIFIED

log = logging.getLogger(__name__)
MODULE = "enroute-waypoint"
JOB_SECONDS = 60
NO_KEY = "sandbox unavailable: E2B_API_KEY is not set"
COST_PER_SECOND = 2 * 0.000014 + 0.5 * 0.0000045  # E2B default size: 2 vCPU, 0.5 GiB
MAX_PHOTO_SIDE = 1024

CHECK_CODE = """import json, sys
sys.path.insert(0, "/tmp/job")
from elevator_check import verify_elevator_out
job = json.load(open("/tmp/job/input.json"))
print(json.dumps(verify_elevator_out(job["report"], job["inputs"])))
"""
# Re-encoding the pixels drops EXIF (GPS, time, phone model) and anything hidden after the image.
PHOTO_CODE = f"""import base64, io
from PIL import Image
Image.MAX_IMAGE_PIXELS = 40_000_000
image = Image.open("/tmp/job/photo")
image.thumbnail(({MAX_PHOTO_SIDE}, {MAX_PHOTO_SIDE}))
out = io.BytesIO()
image.convert("RGB").save(out, format="JPEG", quality=85)
print(base64.b64encode(out.getvalue()).decode())
"""


class SandboxUnavailable(RuntimeError):
    """No sandbox could be started. The message is safe to show."""


class SandboxFailed(RuntimeError):
    """The job ran but failed or returned something unusable."""


def available():
    return bool(os.environ.get("E2B_API_KEY"))


def _sha(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def run_job(code, files, *, template=None, create=None, record=None):
    """Run fixed code with these input files. Returns (stdout, sandbox_id)."""
    if create is None:
        if not available():
            raise SandboxUnavailable(NO_KEY)
        try:
            from e2b_code_interpreter import Sandbox
        except ImportError:
            raise SandboxUnavailable("sandbox unavailable: e2b-code-interpreter is not installed") from None
        create = Sandbox.create
    files = {name: data.encode() if isinstance(data, str) else data for name, data in files.items()}
    line = {"job_id": uuid.uuid4().hex, "module": MODULE, "template": template, "sandbox_id": None,
            "created_at": datetime.now(timezone.utc).isoformat(), "killed_at": None, "seconds": None,
            "internet": False, "input_hashes": [_sha(code.encode()), *map(_sha, files.values())],
            "output_hashes": [], "exit": "create_failed", "est_cost": None}
    started, sandbox = time.monotonic(), None
    try:
        try:
            sandbox = create(template=template, timeout=JOB_SECONDS, allow_internet_access=False,
                             network={"allow_public_traffic": False})
        except Exception as problem:  # E2B's own errors; never show their text, it may name the key
            raise SandboxUnavailable(f"sandbox unavailable: {type(problem).__name__}") from None
        line["sandbox_id"], line["exit"] = getattr(sandbox, "sandbox_id", None), "failed"
        try:
            for name, data in files.items():
                sandbox.files.write(f"/tmp/job/{name}", data)
            result = sandbox.run_code(code, timeout=JOB_SECONDS - 10)
        except Exception as problem:
            raise SandboxFailed(f"sandbox job failed: {type(problem).__name__}") from None
        if result.error:
            raise SandboxFailed(f"sandbox job failed: {result.error.name}")
        out = "".join(result.logs.stdout)
        line["output_hashes"], line["exit"] = [_sha(out.encode())], "ok"
        return out, line["sandbox_id"]
    finally:
        if sandbox is not None:
            try:
                sandbox.kill()
                line["killed_at"] = datetime.now(timezone.utc).isoformat()
            except Exception as problem:  # it still ends at its own timeout
                line["exit"] = "kill_failed"
                log.warning("sandbox kill failed: %s", type(problem).__name__)
        line["seconds"] = round(time.monotonic() - started, 2)
        if sandbox is not None:
            line["est_cost"] = round(line["seconds"] * COST_PER_SECOND, 6)
        (record or (lambda entry: log.info("sandbox %s", json.dumps(entry))))(line)


def check_elevator(report, inputs, **job):
    """verify_elevator_out, run in a sandbox. Returns a Verification."""
    source = Path(__file__).with_name("elevator_check.py").read_bytes()
    out, sandbox_id = run_job(CHECK_CODE, {"elevator_check.py": source,
                                           "input.json": json.dumps({"report": report, "inputs": inputs})},
                              template=os.environ.get("E2B_CHECK_TEMPLATE") or None, **job)
    try:
        found = json.loads(out)
        sound = (found["result"] in (VERIFIED, CONTRADICTED, UNVERIFIABLE) and found["check_id"] == CHECK_ID
                 and found["official_status"] in (AGREES, DISAGREES, SILENT)
                 and found["report_id"] == report["report_id"] and found["ran_at"] == inputs["now"]
                 and isinstance(found["verification_id"], str) and isinstance(found["explanation"], str)
                 and isinstance(found["sources"], list))
    except (ValueError, KeyError, TypeError):
        sound = False
    if not sound:
        raise SandboxFailed("sandbox job failed: the result was not a Verification")
    return {**found, "sandbox_run_id": sandbox_id}


def clean_photo(photo, **job):
    """A small JPEG with the same pixels and nothing else. The photo is opened only inside the sandbox."""
    import base64
    out, _ = run_job(PHOTO_CODE, {"photo": photo}, template=os.environ.get("E2B_PHOTO_TEMPLATE") or None, **job)
    try:
        data = base64.b64decode(out.strip(), validate=True)
    except ValueError:
        data = b""
    if not data.startswith(b"\xff\xd8\xff"):
        raise SandboxFailed("sandbox job failed: the result was not a JPEG")
    return data
