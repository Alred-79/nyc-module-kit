// Talks to the team's FastAPI backend (backend/main.py, API v0.3 in docs/api-contracts.md)
// and turns its shapes into the app's. Backend shapes are copied from backend/schemas.py.
import type {
  AskRequest,
  AskResponse,
  ConfirmStopRequest,
  ConfirmStopResponse,
  DeclineStopRequest,
  DiscoverRequest,
  DiscoverResponse,
  Preferences,
  Recommendation,
  RemoveStopRequest,
  Route,
  RouteRequest,
  SeeRequest,
  SeeResponse,
} from "./types";
import { lineLengthM } from "../lib/geo";
import { findPlace, KNOWN_PLACES, maneuverFrom } from "../lib/places";
import { decodePolyline } from "../lib/polyline";

type BLatLng = { lat: number; lng: number };
export type BCandidate = {
  place_id: string;
  name: string;
  location: BLatLng;
  cuisine: string | null;
  rating: number | null;
  detour_seconds: number | null;
  inspection_grade: string | null;
  inspection_date: string | null;
  is_known_chain: boolean;
  municipal_data_available: boolean;
  source: string;
  category?: string | null;
  address?: string | null;
  open_now?: boolean | null;
  inspection_status?: string | null;
  municipal_source?: string | null;
};
export type BRoute = {
  origin: BLatLng;
  destination: BLatLng;
  stops: BCandidate[];
  duration_seconds: number | null;
  distance_meters: number | null;
  polyline: string | null;
  steps: string[];
  step_details?: { instruction: string; distance_meters: number | null; start: BLatLng | null; end: BLatLng | null }[];
  source: string;
};
type BChatResponse = { trip_id: string; reply: string; candidates: BCandidate[]; pending: { proposal_id: string; candidate: BCandidate } | null; ui?: unknown };
type BSee = {
  status: "supported" | "unsupported";
  observed: { street_signs?: string[]; landmarks?: string[]; businesses?: string[]; image_quality?: string };
  explanation: string;
  description: string | null;
  direction_icon: string | null;
  fallback: boolean;
  step_index: number;
};
export type BPreferences = {
  category: string | null;
  cuisine: string | null;
  max_detour_seconds: number;
  exclude_chains: boolean;
  min_inspection_grade: "A" | "B" | "C" | null;
  discover_opt_in: boolean;
  likes: string[];
};

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status = 0,
  ) {
    super(message);
  }
}

const BASE: string = import.meta.env.VITE_API_BASE ?? "/api/enroute-waypoint";

/** One call to the backend, with errors in plain words (codes from docs/api-contracts.md). */
export async function call<T>(method: "GET" | "POST", path: string, body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Can't reach the Waypoint server. Is the backend running?");
  }
  if (res.ok) return (await res.json()) as T;
  let detail = "";
  try {
    const j = (await res.json()) as { detail?: unknown };
    detail =
      typeof j.detail === "string"
        ? j.detail
        : Array.isArray(j.detail)
          ? j.detail.map((d) => (typeof d === "object" && d && "msg" in d ? String((d as { msg: unknown }).msg) : String(d))).join("; ")
          : "";
  } catch {
    /* no JSON body */
  }
  const say: Record<number, string> = {
    503: "The agent isn't set up on the server yet (AWS Bedrock settings are missing).",
    429: detail ? `Too many requests: ${detail}.` : "The server is busy. Wait a moment and try again.",
    409: detail ? `Couldn't add the stop: ${detail}.` : "Couldn't add the stop.",
    404: detail ? `Not found: ${detail}. If the server restarted, plan the walk again.` : "The server lost this trip. Plan the walk again.",
    422: detail ? `The server couldn't use that: ${detail}` : "The server couldn't use that input.",
    502: detail ? `A service is down (${detail}). Nothing was changed.` : "A service is down. Nothing was changed; try again.",
  };
  throw new ApiError(say[res.status] ?? `The server said ${res.status}${detail ? `: ${detail.slice(0, 160)}` : ""}`, res.status);
}

const LIKE_TO_CATEGORY: Record<string, string> = { "vegetarian-friendly": "vegetarian" };

/** The backend replaces saved preferences on every call, so all of them are sent each time. */
export function toBackendPrefs(p: Preferences, optedIn = false): BPreferences {
  return {
    category: null,
    cuisine: null, // the agent reads the cuisine from the request itself
    max_detour_seconds: Math.min(1800, Math.max(60, Math.round(p.max_detour_seconds))),
    exclude_chains: p.hide_known_chains,
    min_inspection_grade: p.min_inspection_grade,
    discover_opt_in: optedIn,
    likes: p.likes.map((l) => LIKE_TO_CATEGORY[l] ?? l),
  };
}

const titleCase = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export function fromCandidate(c: BCandidate): Recommendation {
  const sources = [{ name: c.source === "simulated" ? "Sample data from the backend" : c.source, as_of: null }];
  if (c.municipal_source) sources.push({ name: c.municipal_source, as_of: null });
  const kind = c.cuisine ?? c.category;
  return {
    place_id: c.place_id,
    name: c.name,
    category: kind ? titleCase(kind) : "Business",
    location: { lat: c.location.lat, lng: c.location.lng },
    rating: c.rating,
    detour_seconds: c.detour_seconds,
    inspection_grade: c.inspection_grade,
    inspection_date: c.inspection_date,
    is_known_chain: c.is_known_chain,
    municipal_data_available: c.municipal_data_available,
    why: [c.address, c.open_now === true ? "Open now" : c.open_now === false ? "Closed now" : null].filter(Boolean).join(" · "),
    sources,
  };
}

/** Backend route → app route. Steps come from step_details when present (they carry positions). */
export function fromRoute(r: BRoute, base: { route_id: string; origin: string; destination: string }): Route {
  const line = r.polyline ? decodePolyline(r.polyline) : [r.origin, ...r.stops.map((s) => s.location), r.destination];
  const details = r.step_details?.length ? r.step_details : null;
  const steps = (details ?? r.steps.map((instruction) => ({ instruction, distance_meters: null, start: null, end: null }))).map((s, i) => ({
    instruction: s.instruction,
    maneuver: maneuverFrom(s.instruction),
    distance_m: s.distance_meters ?? 0,
    duration_s: 0,
    location: s.start ?? line[Math.min(i, line.length - 1)],
  }));
  const distance = r.distance_meters ?? lineLengthM(line);
  return {
    route_id: base.route_id,
    origin: { label: base.origin, location: r.origin },
    destination: { label: base.destination, location: r.destination },
    stops: r.stops.map((s) => ({ place_id: s.place_id, name: s.name, location: s.location })),
    polyline: line,
    distance_m: distance,
    duration_s: r.duration_seconds ?? Math.round(distance / 1.3),
    steps,
    source: r.source === "simulated" ? "Demo directions from the backend" : `Walking route (${r.source})`,
    as_of: new Date().toISOString(),
    simulated: r.source === "simulated",
  };
}

/** Plain words for the backend's Discover reason codes (docs/api-contracts.md). */
export const DISCOVER_REASONS: Record<string, string> = {
  not_opted_in: "Discover is off.",
  navigation_inactive: "Start a route first.",
  invalid_gps: "Waiting for a usable location.",
  baseline_required: "Starting point saved. Suggestions begin after you walk a bit.",
  insufficient_movement: "Keep walking: checks happen every 200 m.",
  cooldown_active: "Next suggestion possible 2 minutes after the last one.",
  no_related_categories: "Nothing related to your likes ahead. Add likes in Preferences.",
  no_eligible_candidates: "Nothing suitable ahead right now.",
  search_unavailable: "Place search is down; will try again as you walk.",
  busy: "The assistant is busy; the next update will check.",
};

// One walk at a time, like the backend's in-memory store.
const trip = { id: null as string | null, origin: "", destination: "" };

export const liveApi = {
  async route(req: RouteRequest): Promise<Route> {
    const origin = typeof req.origin === "string" ? findPlace(req.origin) : { name: "Your location", location: req.origin };
    if (!origin) throw new ApiError(`I can't find "${req.origin}" yet. Try: ${KNOWN_PLACES.slice(0, 4).map((p) => p.name).join(", ")}.`);
    const dest = findPlace(req.destination);
    if (!dest) throw new ApiError(`I can't look up "${req.destination}" yet (address lookup isn't connected). Try: ${KNOWN_PLACES.slice(0, 5).map((p) => p.name).join(", ")}.`);
    const res = await call<{ trip_id: string; route: BRoute }>("POST", "/trips", {
      origin: origin.location,
      destination: dest.location,
      preferences: req.preferences ? toBackendPrefs(req.preferences, req.optedIn) : undefined,
    });
    Object.assign(trip, { id: res.trip_id, origin: origin.name, destination: dest.name });
    return fromRoute(res.route, { route_id: res.trip_id, origin: origin.name, destination: dest.name });
  },

  async ask(req: AskRequest & { optedIn?: boolean }): Promise<AskResponse> {
    if (!trip.id) throw new ApiError("Plan a walk first.");
    const message = req.preferences.avoid ? `${req.message} (avoid: ${req.preferences.avoid})` : req.message;
    const res = await call<BChatResponse>("POST", "/chat", {
      message,
      trip_id: trip.id,
      location: req.location ?? undefined,
      preferences: toBackendPrefs(req.preferences, req.optedIn),
    });
    trip.id = res.trip_id;
    const recommendations = res.candidates.map(fromCandidate);
    if (res.pending && !recommendations.some((r) => r.place_id === res.pending!.candidate.place_id)) {
      recommendations.push(fromCandidate(res.pending.candidate));
    }
    return {
      reply: res.reply,
      recommendations,
      chains_skipped: 0,
      ui: res.ui,
      pending: res.pending ? { proposal_id: res.pending.proposal_id, place_id: res.pending.candidate.place_id } : null,
      simulated: res.candidates.length > 0 && res.candidates.every((c) => c.source === "simulated"),
    };
  },

  async confirmStop(req: ConfirmStopRequest): Promise<ConfirmStopResponse> {
    if (!trip.id || !req.proposal_id) throw new ApiError("Ask the agent to add the stop first.");
    const r = await call<BRoute>("POST", `/trips/${trip.id}/confirm`, { proposal_id: req.proposal_id, accept: true });
    return { route: fromRoute(r, { route_id: trip.id, origin: trip.origin, destination: trip.destination }) };
  },

  async declineStop(req: DeclineStopRequest): Promise<void> {
    if (!trip.id) return;
    await call<BRoute>("POST", `/trips/${trip.id}/confirm`, { proposal_id: req.proposal_id, accept: false });
  },

  async removeStop(req: RemoveStopRequest): Promise<ConfirmStopResponse> {
    if (!trip.id) throw new ApiError("Plan a walk first.");
    const r = await call<BRoute>("POST", `/trips/${trip.id}/remove-stop`, { place_id: req.place_id });
    return { route: fromRoute(r, { route_id: trip.id, origin: trip.origin, destination: trip.destination }) };
  },

  async see(req: SeeRequest): Promise<SeeResponse> {
    if (!trip.id) throw new ApiError("Plan a walk first.");
    const r = await call<BSee>("POST", "/see", { trip_id: trip.id, photo: req.photo, step_index: req.step_index, location: req.location ?? undefined });
    const o = r.observed ?? {};
    return {
      guidance: r.explanation,
      description: r.description,
      evidence: [...(o.street_signs ?? []).map((x) => `sign "${x}"`), ...(o.landmarks ?? []), ...(o.businesses ?? [])],
      matches_route: r.status === "supported" && !r.fallback,
      step_index: r.step_index,
      simulated: false,
    };
  },

  /** Send every location update; the backend applies the walking and cooldown rules and never calls a model. */
  async discover(req: DiscoverRequest & { optedIn?: boolean }): Promise<DiscoverResponse> {
    if (!trip.id) return { suggestion: null, reason: DISCOVER_REASONS.navigation_inactive, code: "navigation_inactive", simulated: false };
    const r = await call<{ suggestions: BCandidate[]; reason: string | null }>("POST", "/discover", {
      trip_id: trip.id,
      location: req.location,
      preferences: toBackendPrefs(req.preferences, req.optedIn ?? true),
    });
    const s = r.suggestions[0];
    return {
      suggestion: s ? fromCandidate(s) : null,
      reason: s ? "Something you might like is on your way." : DISCOVER_REASONS[r.reason ?? ""] ?? "No suggestion right now.",
      code: r.reason,
      simulated: false,
    };
  },
};

export const LIVE_CAPABILITIES = {
  removeStop: true,
  stopsViaAgent: true,
  see: true,
  discover: true,
  /** The backend decides when to suggest; the app sends every location update. */
  discoverServerGated: true,
} as const;
