"""What the owner's host loads (plan/SHARED.md section 5.2): router, handlers, jobs, and the functions and
check named in manifest.json. Top-level imports need only the standard library and foundation/."""
import sys
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from backend import intake as _intake  # noqa: E402
from backend import main as _main  # noqa: E402
from backend import watch as _watch  # noqa: E402
from backend.elevator_check import verify_elevator_out  # noqa: E402,F401  (the host's verify_report calls it)


def intake(photo=None, audio=None, text=None, *, kind=None):
    """Photo bytes or text -> reply with a draft Report. Reads only; submits nothing."""
    watch = _watch.shared()
    return _intake.intake(photo, audio, text, kind=kind, data=watch.data, now=watch.clock())


def latest_departure(origin, destination, *, arrive_by, step_free=False, ban=None):
    return _watch.shared().latest_departure(origin, destination, arrive_by=arrive_by, step_free=step_free, ban=ban)


def route_affected(plan):
    return _watch.shared().route_affected(plan)


def watch_trip(trip):
    return _watch.shared().watch_trip(trip)


def check_saved_trips():
    watch = _watch.shared()
    watch.expire_reports()
    watch.recheck()


handlers = {
    "report.verified": lambda payload: _watch.shared().on_report_verified(payload),
    "report.expired": lambda payload: _watch.shared().on_report_expired(payload),
}
jobs = [{"name": "check-saved-trips", "every": "5m", "run": check_saved_trips}]

try:
    router = _main.build_router()
except ImportError:  # FastAPI not installed (repository checks)
    router = None
