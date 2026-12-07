"""Endpoints for elevators, reports and watched subway trips. Described in docs/api-contracts.md."""
from .elevator_tools import session_reporter
from .intake import intake
from .reports import ReportRefused
from .schemas import ConfirmRequest, DepartureRequest, IntakeRequest, PlanRequest, ReportRequest
from .watch import parse_time, shared

CHANNELS = ("web", "text", "voice", "photo")


def add_routes(router, read_photo, watch=None):
    from fastapi import HTTPException
    watch = watch or shared()

    def checked(action):
        try:
            return action()
        except ValueError as problem:
            raise HTTPException(422, str(problem))

    def saved_trip(trip_id):
        try:
            return watch.view(trip_id)
        except KeyError:
            raise HTTPException(404, "unknown trip")

    @router.get("/elevators")
    def elevators(station: str):
        return watch.elevator_status(station)

    @router.post("/intake")
    def read_intake(req: IntakeRequest):
        photo = read_photo(req.photo) if req.photo else None
        if photo:
            from .agent import missing_env
            if missing_env():
                raise HTTPException(503, "Bedrock is not configured; set " + ", ".join(missing_env()))
        try:
            return intake(photo=photo, text=req.text, kind=req.kind, data=watch.data, now=watch.clock())
        except Exception as problem:  # boto3 errors; boto3 is not imported here
            raise HTTPException(502, f"the photo could not be read ({type(problem).__name__}); type the words instead")

    @router.post("/reports")
    def report(req: ReportRequest):
        if req.channel not in CHANNELS:
            raise HTTPException(422, "channel must be one of " + ", ".join(CHANNELS))
        if req.equipment_id not in watch.data.elevators():
            raise HTTPException(422, "unknown elevator; use an equipment_id from /elevators or /intake")
        if req.media_hash is not None and not req.media_hash.startswith("sha256:"):
            raise HTTPException(422, "media_hash must come from /intake")
        seen = checked(lambda: parse_time(req.observed_at, "observed_at")) if req.observed_at else None
        try:
            return watch.report_elevator(req.equipment_id, observed_at=seen, channel=req.channel,
                                         reporter=session_reporter(req.session_id), media_hash=req.media_hash,
                                         parse_confidence=req.parse_confidence)
        except ReportRefused as problem:
            raise HTTPException(429 if "a day" in str(problem) else 422, str(problem))

    @router.post("/latest-departure")
    def latest_departure(req: DepartureRequest):
        return checked(lambda: watch.latest_departure(req.origin, req.destination, arrive_by=req.arrive_by,
                                                      step_free=req.step_free))

    @router.post("/route-affected")
    def route_affected(req: PlanRequest):
        return checked(lambda: watch.route_affected(req.plan))

    @router.post("/transit-trips")
    def save_trip(req: DepartureRequest):
        return checked(lambda: watch.watch_trip(
            {"origin": req.origin, "destination": req.destination, "arrive_by": req.arrive_by,
             "step_free": req.step_free}, owner=req.session_id))

    @router.get("/transit-trips/{trip_id}")
    def get_saved_trip(trip_id: str):
        saved_trip(trip_id)
        watch.expire_reports()
        watch.recheck()
        return saved_trip(trip_id)

    @router.post("/transit-trips/{trip_id}/confirm")
    def confirm_replan(trip_id: str, req: ConfirmRequest):
        saved_trip(trip_id)
        try:
            return watch.decide(trip_id, req.proposal_id, req.accept)
        except KeyError:
            raise HTTPException(404, "unknown or already answered proposal")
