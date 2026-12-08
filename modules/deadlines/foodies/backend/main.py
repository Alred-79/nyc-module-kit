"""Foodies application API. Run with uvicorn backend.main:app."""
import hashlib
import json
import os
import threading
import time
from contextlib import asynccontextmanager
from functools import cache
from typing import Annotated
from uuid import uuid4

import boto3
from botocore.config import Config
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .auth import Identity
from .models import ChecklistChange, Finding, Observation, Profile, Question, Shift, ShiftComparison
from .store import Conflict, DynamoStore, SQLiteStore, change
from .uploads import mount_uploads
from .worker import Worker, timestamp

Idempotency = Annotated[str | None, Header(alias="Idempotency-Key", min_length=1, max_length=128)]
TERMINAL = {"completed", "partial"}


def create_app(*, mode=None, db_path=None, start_worker=True, local_public=False):
    mode = "live" if local_public else mode or os.getenv("SCOUT_MODE", "fixture")
    region = os.getenv("AWS_REGION", "us-east-2")
    bucket = os.getenv("SCOUT_UPLOAD_BUCKET")
    s3 = textract = None
    planner_options = {}
    if local_public or mode == "fixture":
        if (os.getenv("ECS_CONTAINER_METADATA_URI_V4") or os.getenv("ECS_CONTAINER_METADATA_URI")
                or os.getenv("AWS_EXECUTION_ENV", "").startswith("AWS_ECS")):
            raise RuntimeError("Set SCOUT_MODE=live for hosted deployments")
        if local_public:
            profile = os.getenv("SCOUT_LOCAL_BEDROCK_PROFILE", "").strip()
            if profile and not os.getenv("BEDROCK_MODEL_ID"):
                raise RuntimeError("Set BEDROCK_MODEL_ID for the chosen local Bedrock profile")
            planner_options = {"use_model": bool(profile), "profile_name": profile or None}
            store = SQLiteStore(db_path or os.getenv("SCOUT_LOCAL_DB_PATH", ".data/foodies-public.sqlite3"))
        else:
            store = SQLiteStore(db_path or os.getenv("SCOUT_DB_PATH", ".data/curbside.sqlite3"))
    elif mode == "live":
        config = Config(connect_timeout=3, read_timeout=20, retries={"mode": "standard", "max_attempts": 3})
        table = os.environ["SCOUT_TABLE"]
        store = DynamoStore(lambda: boto3.session.Session(region_name=region).resource(
            "dynamodb", config=config).Table(table))
        if bucket and os.getenv("SCOUT_TEXTRACT", "1") == "1":
            # The regional endpoint keeps browser uploads from following an S3 redirect.
            s3 = boto3.client("s3", region_name=region, endpoint_url=f"https://s3.{region}.amazonaws.com",
                              config=config)
            textract = boto3.client("textract", region_name=region, config=config)
    else:
        raise RuntimeError("SCOUT_MODE must be fixture or live")
    worker = Worker(store, mode, planner_options=planner_options)
    identity = Identity("local" if local_public else mode, store, region, os.getenv("COGNITO_POOL_ID"), os.getenv("COGNITO_CLIENT_ID"))
    planner_slots = threading.BoundedSemaphore(2)

    @asynccontextmanager
    async def lifespan(app):
        if start_worker:
            worker.start()
        try:
            yield
        finally:
            if start_worker:
                worker.stop()

    app = FastAPI(title="Foodies", version="1.0.0", lifespan=lifespan)
    app.state.store = store
    app.state.worker = worker
    defaults = "http://localhost:8081,http://127.0.0.1:8081,http://localhost:19006" if mode == "fixture" else ""
    origins = [o.strip() for o in os.getenv("SCOUT_CORS_ORIGINS", defaults).split(",") if o.strip()]
    if local_public:
        from .local_web import protect_loopback
        protect_loopback(app)
    elif origins:
        app.add_middleware(CORSMiddleware, allow_origins=origins,
                           allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
                           allow_headers=["Authorization", "Content-Type", "Idempotency-Key"])

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Exclude submitted values and OCR text from diagnostics.
        return JSONResponse(status_code=422, content={"detail": [
            {"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()
        ]})

    @app.exception_handler(Conflict)
    async def write_conflict(request, exc):
        return JSONResponse(status_code=409, content={"detail": "Concurrent change. Try again."})

    @app.get("/health")
    def health():
        return {"status": "ok", "mode": mode, **({"auth": "local"} if local_public else {})}

    @app.post("/v1/demo-session", status_code=201)
    def demo_session():
        return identity.demo_session()

    def budget(pk, action, limit):
        if mode == "fixture":
            return
        hour = int(time.time()) // 3600

        def increment(value):
            count = (value or {}).get("count", 0)
            if count >= limit:
                raise HTTPException(429, "Hourly request limit reached", headers={"Retry-After": str(3600 - int(time.time()) % 3600)})
            return {"count": count + 1, "expires": (hour + 2) * 3600}
        change(store, pk, f"budget#{action}#{hour}", increment)

    def submit(pk, kind, payload, key, *, prepare=None):
        stable = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        digest = hashlib.sha256(stable.encode()).hexdigest()
        job_id = hashlib.sha256(key.encode()).hexdigest()[:32] if key else uuid4().hex
        sk = "job#" + job_id
        if not store.get(pk, sk)[1]:
            budget(pk, "jobs", 60)
            job = {"id": job_id, "kind": kind, "request": payload, "digest": digest,
                   "created_at": timestamp(), "status": "queued", "stage": "Queued",
                   "report_id": None, "error": None, "due": int(time.time())}
            if prepare:
                job.update(facts=prepare(), status="completed", stage="Checklist guidance ready", report_id=job_id)
                job.pop("due")
            try:
                store.put(pk, sk, job, 0)
                if job["status"] == "queued":
                    worker.wake.set()
                return {"id": job_id, "status": job["status"]}
            except Conflict:
                pass
        job = store.get(pk, sk)[1]
        if job["digest"] != digest or job["kind"] != kind:
            raise HTTPException(409, "This idempotency key belongs to another request")
        return {"id": job_id, "status": job["status"]}

    @app.post("/v1/recommendation-jobs", status_code=202)
    def recommendation(body: Shift, key: Idempotency = None, pk: str = Depends(identity)):
        from .domain import validate_shift
        payload = body.model_dump(mode="json", exclude_none=True)
        try:
            validate_shift(payload)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        return submit(pk, "recommendation", payload, key)

    @app.post("/v1/compliance-jobs", status_code=202)
    def compliance(body: Finding, key: Idempotency = None, pk: str = Depends(identity)):
        payload = body.model_dump(mode="json", exclude_none=True)
        if body.upload_id:
            entry = store.get(pk, "upload#" + body.upload_id)[1]
            if not entry or entry["expires"] <= time.time():
                raise HTTPException(404, "Upload not found")
            if "fields" not in entry:
                raise HTTPException(409, "Extract the upload and confirm its fields first")
        if mode != "live":
            return submit(pk, "compliance", payload, key)
        from .domain import compliance as match_finding

        def prepare():
            return {**match_finding(payload, mode=mode), "planner": {"source": "rules"}}

        return submit(pk, "compliance", payload, key, prepare=prepare)

    def owned_job(pk, job_id):
        job = store.get(pk, "job#" + job_id)[1]
        if not job:
            raise HTTPException(404, "Job not found")
        return job

    def must_have_report(job):
        if not job or job["status"] not in TERMINAL:
            raise HTTPException(404, "Report not found")
        return job

    def summary(job):
        return {key: job[key] for key in ("id", "kind", "created_at", "request")}

    def result(job):
        return {**job["facts"], **summary(job)}

    @app.get("/v1/jobs/{job_id}")
    def status(job_id: str, pk: str = Depends(identity)):
        job = owned_job(pk, job_id)
        return {k: job[k] for k in ("id", "status", "stage", "report_id", "error")}

    @app.get("/v1/reports/{report_id}")
    def report(report_id: str, pk: str = Depends(identity)):
        return result(must_have_report(owned_job(pk, report_id)))

    @app.post("/v1/reports/{report_id}/save")
    def save(report_id: str, pk: str = Depends(identity)):
        job = must_have_report(owned_job(pk, report_id))
        try:
            store.put(pk, "saved#" + report_id, summary(job), 0)
        except Conflict:
            pass
        return {"id": report_id, "saved": True}

    @app.get("/v1/reports")
    def list_saved(pk: str = Depends(identity)):
        return {"reports": sorted(store.records(pk, "saved#"), key=lambda r: r["created_at"], reverse=True)}

    def run_planner(pk, operation, *args):
        if not planner_slots.acquire(blocking=False):
            raise HTTPException(429, "Planner busy. Try again shortly.")
        try:
            budget(pk, "ask", 30)
            return operation(*args, **planner_options)
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(503, "Planner unavailable. Your report is still available.") from None
        finally:
            planner_slots.release()

    @app.post("/v1/reports/{report_id}/ask")
    def ask(report_id: str, body: Question, pk: str = Depends(identity)):
        from .agent import answer_from_report
        facts = must_have_report(owned_job(pk, report_id))["facts"]
        return run_planner(pk, answer_from_report, facts, body.question)

    @app.post("/v1/shift-comparisons")
    def compare(body: ShiftComparison, pk: str = Depends(identity)):
        reports = [result(must_have_report(owned_job(pk, report_id)))
                   for report_id in (body.first_report_id, body.second_report_id)]
        if any(r["kind"] != "recommendation" for r in reports):
            raise HTTPException(422, "Both reports must be shift recommendations")
        first, second = reports
        if first.get("mode") not in {"fixture", "live"} or first["mode"] != second.get("mode"):
            raise HTTPException(422, "Choose reports from the same evidence mode")
        from .agent import compare_shifts
        return run_planner(pk, compare_shifts, first, second, body.question)

    @app.patch("/v1/checklists/{report_id}/items/{item_id}")
    def checklist(report_id: str, item_id: str, body: ChecklistChange, pk: str = Depends(identity)):
        def edit(job):
            must_have_report(job)
            for item in job["facts"].get("items", []):
                if item["id"] == item_id:
                    item["complete"] = body.completed
                    return job
            raise HTTPException(404, "Checklist item not found")
        return result(change(store, pk, "job#" + report_id, edit))

    @app.get("/v1/profile")
    def profile(pk: str = Depends(identity)):
        return store.get(pk, "profile")[1] or {}

    @app.put("/v1/profile")
    def set_profile(body: Profile, pk: str = Depends(identity)):
        return change(store, pk, "profile", lambda _: body.model_dump(mode="json"))

    @app.get("/v1/location-search")
    def location_search(q: Annotated[str, Query(min_length=3, max_length=120)], pk: str = Depends(identity)):
        from .geocode import search_addresses

        query = q.strip()
        if len(query) < 3:
            raise HTTPException(422, "Enter at least three characters of a NYC address.")
        if mode != "live":
            raise HTTPException(404, "NYC address search is available in a live workspace.")
        budget(pk, "address", 40)
        try:
            return {"results": search_addresses(query)}
        except (OSError, ValueError):
            raise HTTPException(503, "NYC address search is unavailable. Try again or use coordinates.") from None

    @app.post("/v1/observations", status_code=201)
    def observation(body: Observation, pk: str = Depends(identity)):
        from .domain import valid_candidate_id
        if not valid_candidate_id(body.candidate_id):
            raise HTTPException(422, "Choose a location from the scan.")
        budget(pk, "observations", 60)
        obs_id = uuid4().hex
        value = body.model_dump(mode="json")
        store.put(pk, "obs#" + obs_id, {**value, "id": obs_id, "expires": int(body.expires_at.timestamp())}, 0)
        return {"id": obs_id, **value}

    mount_uploads(app, store, identity, mode, bucket, s3, textract, budget)
    return app


@cache
def _default_app():
    return create_app()


def __getattr__(name):
    # Uvicorn imports backend.main:app. Importing the factory for a local session
    # must not initialize hosted clients or open the fixture database.
    if name == "app":
        return _default_app()
    raise AttributeError(name)
