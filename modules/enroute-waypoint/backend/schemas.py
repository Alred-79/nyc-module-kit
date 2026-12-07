"""Shared contracts between the frontend, the agent and the navigation/intelligence tools.

Plain dataclasses so tests run without pydantic. FastAPI accepts these as request bodies.
Field names follow the development plan; see docs/api-contracts.md.
"""
from dataclasses import asdict, dataclass, field
from typing import List, Optional, Union

DEFAULT_MAX_DETOUR_SECONDS = 300  # five minutes
MAX_DETOUR_CEILING_SECONDS = 1800


@dataclass
class LatLng:
    lat: float
    lng: float


@dataclass
class Preferences:
    category: Optional[str] = None          # "restaurant", "cafe", "store"
    cuisine: Optional[str] = None           # "thai", "pizza"
    max_detour_seconds: int = DEFAULT_MAX_DETOUR_SECONDS
    exclude_chains: bool = True
    min_inspection_grade: Optional[str] = None  # "A", "B" or "C"
    discover_opt_in: bool = False
    likes: List[str] = field(default_factory=list)  # e.g. ["coffee", "books"]; used by Discover


@dataclass
class Candidate:
    place_id: str
    name: str
    location: LatLng
    cuisine: Optional[str] = None
    rating: Optional[float] = None
    detour_seconds: Optional[int] = None
    inspection_grade: Optional[str] = None
    inspection_date: Optional[str] = None   # ISO date; shown, never treated as a guarantee
    is_known_chain: bool = False
    municipal_data_available: bool = False
    source: str = "simulated"   # "nyc-dohmh+google-places", "nyc-dohmh", "google-places", "simulated"
    # Extra fields from navigation/ (docs/navigation.md); None when unknown.
    category: Optional[str] = None
    address: Optional[str] = None
    user_rating_count: Optional[int] = None
    open_now: Optional[bool] = None
    inspection_status: Optional[str] = None
    municipal_source: Optional[str] = None


@dataclass
class Route:
    origin: LatLng
    destination: LatLng
    stops: List[Candidate] = field(default_factory=list)
    duration_seconds: Optional[int] = None
    distance_meters: Optional[int] = None
    polyline: Optional[str] = None          # Google encoded polyline, precision 5
    steps: List[str] = field(default_factory=list)
    step_details: List[dict] = field(default_factory=list)  # {instruction, distance_meters, start, end}
    source: str = "simulated"


@dataclass
class ChatRequest:
    message: str
    trip_id: Optional[str] = None
    origin: Optional[LatLng] = None
    destination: Optional[LatLng] = None
    preferences: Optional[Preferences] = None
    location: Optional[LatLng] = None       # current GPS position, if shared
    photo: Optional[str] = None             # image data URL; used for this message only, never stored
    step_index: int = 0                     # the route step the photo is about


@dataclass
class TripRequest:
    origin: LatLng
    destination: LatLng
    preferences: Optional[Preferences] = None


@dataclass
class SeeRequest:
    trip_id: str
    photo: str                              # image data URL, face-blurred and EXIF-free
    step_index: int = 0
    location: Optional[LatLng] = None


@dataclass
class DiscoverRequest:
    trip_id: str
    location: LatLng
    preferences: Optional[Preferences] = None


@dataclass
class DiscoverResponse:
    suggestions: List[Candidate] = field(default_factory=list)  # at most one per check
    reason: Optional[str] = None            # why there is no suggestion; see docs/api-contracts.md


@dataclass
class RemoveStopRequest:
    place_id: str


@dataclass
class Proposal:
    proposal_id: str
    candidate: Candidate


@dataclass
class ChatResponse:
    trip_id: str
    reply: str
    candidates: List[Candidate] = field(default_factory=list)
    pending: Optional[Proposal] = None       # a stop waiting for the user's confirmation


@dataclass
class ConfirmRequest:
    proposal_id: str
    accept: bool


@dataclass
class IntakeRequest:
    text: Optional[str] = None
    photo: Optional[str] = None             # image data URL, faces already blurred; read once, never stored
    kind: Optional[str] = None              # "elevator_out", "no_heat" or "summons"; guessed only if clear


@dataclass
class ReportRequest:
    equipment_id: str                       # MTA elevator number, such as "EL708"
    session_id: str                         # the app's trip_id; stored only as a pseudonym
    observed_at: Optional[str] = None       # ISO time; now when missing
    channel: str = "text"                   # "web", "text", "voice" or "photo"
    media_hash: Optional[str] = None        # from /intake, for a photo
    parse_confidence: float = 1.0           # from /intake


@dataclass
class DepartureRequest:
    origin: Union[str, dict]                # station name, {"station_id"} or {"lat", "lon"}
    destination: Union[str, dict]
    arrive_by: str                          # ISO time; New York time when it has no offset
    step_free: bool = False
    session_id: Optional[str] = None        # with /transit-trips: lets the chat agent see the trip


@dataclass
class PlanRequest:
    plan: dict


def preference_errors(p: Preferences) -> List[str]:
    """Return problems with a Preferences object; empty list means valid."""
    errors = []
    if not isinstance(p.max_detour_seconds, int) or not 0 < p.max_detour_seconds <= MAX_DETOUR_CEILING_SECONDS:
        errors.append(f"max_detour_seconds must be between 1 and {MAX_DETOUR_CEILING_SECONDS}")
    if p.min_inspection_grade not in (None, "A", "B", "C"):
        errors.append("min_inspection_grade must be A, B or C")
    return errors


def location_errors(*points) -> List[str]:
    """Return problems with coordinates; None entries are skipped."""
    return ["lat must be -90 to 90 and lng -180 to 180" for p in points
            if p is not None and not (-90 <= p.lat <= 90 and -180 <= p.lng <= 180)]


def to_dict(obj):
    return asdict(obj)
