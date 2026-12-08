"""One bounded worker per process; durable facts form the retry boundary before model inference."""
import logging
import threading
import time
from datetime import datetime, timezone
from uuid import uuid4

from .store import Conflict, change


LEASE_SECONDS = 90
log = logging.getLogger("curbside.worker")


class LostLease(Exception):
    pass


def timestamp():
    return datetime.now(timezone.utc).isoformat()


class Worker:
    def __init__(self, store, mode, *, planner_options=None):
        self.store = store
        self.mode = mode
        self.planner_options = planner_options or {}
        self.stop_event = threading.Event()
        self.wake = threading.Event()
        self.thread = threading.Thread(target=self.run, name="scout-worker", daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.wake.set()
        self.thread.join(timeout=5)

    def run(self):
        while not self.stop_event.is_set():
            try:
                keys = self.store.ready(int(time.time()))
                for pk, sk in keys:
                    if self.stop_event.is_set():
                        return
                    self.process(pk, sk)
            except Exception as exc:
                log.error("queue_poll_failed error_type=%s", type(exc).__name__)
            self.wake.wait(timeout=1)
            self.wake.clear()

    def process(self, pk, sk):
        lease = uuid4().hex
        now = int(time.time())
        rev, job = self.store.get(pk, sk)
        if not job or job.get("due", now + 1) > now:
            return
        job.update(status="running", lease=lease, due=now + LEASE_SECONDS)
        if not job.get("facts"):
            job["stage"] = "Checking area evidence" if job["kind"] == "recommendation" else "Retrieving guidance"
        try:
            self.store.put(pk, sk, job, rev)
        except Conflict:
            return

        def update(edit):
            def guarded(current):
                if not current or current.get("lease") != lease or current.get("due", 0) <= time.time():
                    raise LostLease()
                edit(current)
                return current
            return change(self.store, pk, sk, guarded)

        finished = threading.Event()

        def renew():
            while not finished.wait(LEASE_SECONDS / 3):
                try:
                    update(lambda current: current.update(due=int(time.time()) + LEASE_SECONDS))
                except (Conflict, LostLease):
                    return
                except Exception as exc:
                    log.error("lease_renewal_failed error_type=%s", type(exc).__name__)

        heartbeat = threading.Thread(target=renew, daemon=True)
        heartbeat.start()
        try:
            facts = job.get("facts")
            if facts is None:
                from . import domain
                if job["kind"] == "recommendation":
                    observations = self.store.records(pk, "obs#")
                    facts = domain.recommend(job["request"], mode=self.mode, observations=observations)
                else:
                    facts = domain.compliance(job["request"], mode=self.mode)
                update(lambda current: current.update(facts=facts, stage="Preparing report"))
            from .agent import answer_from_report
            explanation = answer_from_report(facts, **self.planner_options)
            status = "partial" if facts.get("partial") or explanation["planner"]["source"] == "fallback" else "completed"

            def complete(current):
                current["facts"]["narrative"] = explanation["answer"]
                current["facts"]["planner"] = explanation["planner"]
                current.update(status=status, stage="Report ready", report_id=current["id"])
                for field in ("due", "lease"):
                    current.pop(field)
            update(complete)
        except LostLease:
            pass
        except Exception as exc:
            log.error("job_failed job=%s error_type=%s", job["id"], type(exc).__name__)

            def failed(current):
                current.update(status="failed", stage="Could not finish", error="The job could not finish. Retry this request.")
                current.pop("due")
                current.pop("lease")
            try:
                update(failed)
            except LostLease:
                pass
        finally:
            finished.set()
            heartbeat.join(timeout=1)
