"""Local stand-in for the owner's reports store (foundation/reports.py), which does not exist yet.

Same names and Report shape as plan/SHARED.md sections 6 and 7, kept in memory. When the owner ships
theirs, the host calls verify_elevator_out and sends us report.verified, and this file can go.
Here a reporter is one app session; only the owner's sign-in can tell real people apart.
"""
import uuid
from datetime import datetime, timedelta

from . import mta
from .elevator_check import CLOCK_SKEW, EXPIRES_AFTER

MAX_PER_DAY = 20


class ReportRefused(ValueError):
    pass


class Reports:
    def __init__(self, clock):
        self.clock, self.reports, self.verifications = clock, {}, {}

    def submit(self, subject_key, *, observed_at, channel, reporter, media_hash=None, parse_confidence=1,
               origin="builder"):
        now = self.clock()
        if observed_at > now + CLOCK_SKEW:
            raise ReportRefused("observed_at is in the future")
        if now - observed_at > EXPIRES_AFTER:
            raise ReportRefused("that was more than 4 hours ago, so it no longer counts")
        today = [r for r in self.reports.values() if r["reporter"] == reporter
                 and now - datetime.fromisoformat(r["created_at"]) < timedelta(days=1)]
        if len(today) >= MAX_PER_DAY:
            raise ReportRefused("at most 20 reports a day")
        report = {
            "report_id": "rep-" + uuid.uuid4().hex[:12], "kind": "elevator_out", "subject_key": subject_key,
            "claim": {"field": "status", "value": "out"}, "observed_at": mta.iso(observed_at),
            "reported_at": mta.iso(now), "reporter": reporter, "channel": channel, "media_hash": media_hash,
            "parse_confidence": parse_confidence, "region": "nyc", "state": "submitted",
            "replayed": origin == "replayed", "origin": origin,
            "confirmations": {"agree": 0, "disagree": 0, "unsure": 0},
            "expires_at": mta.iso(observed_at + EXPIRES_AFTER), "created_at": mta.iso(now)}
        self.reports[report["report_id"]] = report
        return report

    def query(self, equipment_id):
        return [r for r in self.reports.values() if r["subject_key"]["value"] == equipment_id]

    def settle(self, report, verification):
        report["state"] = verification["result"]
        self.verifications[report["report_id"]] = verification

    def expire(self):
        """Mark reports past expires_at. Returns the ones that expired just now."""
        now = self.clock()
        done = [r for r in self.reports.values()
                if r["state"] != "expired" and datetime.fromisoformat(r["expires_at"]) <= now]
        for report in done:
            report["state"] = "expired"
        return done
