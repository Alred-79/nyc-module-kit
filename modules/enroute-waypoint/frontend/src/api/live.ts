// Talks to Person 1's FastAPI backend (backend/main.py) and turns its shapes into the app's.
//
// What the backend has today:  POST /chat, POST /trips/{id}/confirm, GET /trips/{id}, GET /health.
// What it doesn't have yet:     route planning, removing a stop, See (photo), Discover, `ui`.
// For those the app says plainly that they aren't connected, instead of making answers up.
import type {
  AskRequest,
  AskResponse,
  ConfirmStopRequest,
  ConfirmStopResponse,
  DeclineStopRequest,
  DiscoverRequest,
  DiscoverResponse,
  LatLng,
  Preferences,
  Recommendation,
  RemoveStopRequest,
  Route,
  RouteRequest,
  SeeRequest,
  SeeResponse,
} from "./types";
import { distanceM, lineLengthM } from "../lib/geo";
import { findPlace, KNOWN_PLACES, maneuverFrom } from "../lib/places";

/** Backend shapes, copied from backend/schemas.py. */
type BLatLng = { lat: number; lng: number };
type BCandidate = {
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
};
type BRoute = {
  origin: BLatLng;
  destination: BLatLng;
  stops: BCandidate[];
  duration_seconds: number | null;
  distance_meters: number | null;
  polyline: string | null;
  steps: string[];
  source: string;
};
type BChatResponse = { trip_id: string; reply: string; candidates: BCandidate[]; pending: { proposal_id: string; candidate: BCandidate } | null; ui?: unknown };
type BPreferences = {
  category: string | null;
  cuisine: string | null;
  max_detour_seconds: number;
  exclude_chains: boolean;
  min_inspection_grade: "A" | "B" | "C" | null;
  discover_opt_in: boolean;
};

export class ApiError extends Error {}

const WALK_M_PER_S = 1.3;
const BASE: string = import.meta.env.VITE_API_BASE ?? "/api/enroute-waypoint";

async function call<T>(method: "GET" | "POST", path: string, body?: unknown): Promise<T> {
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
    detail = typeof j.detail === "string" ? j.detail : Array.isArray(j.detail) ? j.detail.join("; ") : "";
  } catch {
    /* no JSON body */
  }
  if (res.status === 503) throw new ApiError("The agent isn't set up on the server yet (AWS Bedrock settings are missing). Ask Person 1, or switch to simulated data.");
  if (res.status === 409) throw new ApiError(detail ? `Couldn't add the stop: ${detail}.` : "Couldn't add the stop.");
  if (res.status === 404) throw new ApiError("The server lost this trip (it may have restarted). Plan the walk again.");
  if (res.status === 422) throw new ApiError(detail ? `The server rejected a setting: ${detail}` : "The server rejected a setting.");
  throw new ApiError(`The server said ${res.status}${detail ? `: ${detail.slice(0, 160)}` : ""}`);
}

export function toBackendPrefs(p: Preferences, optedIn = false): BPreferences {
  return {
    category: null,
    cuisine: null, // the agent reads the cuisine from the request itself
    max_detour_seconds: Math.min(1800, Math.max(60, Math.round(p.max_detour_seconds))),
    exclude_chains: p.hide_known_chains,
    min_inspection_grade: p.min_inspection_grade,
    discover_opt_in: optedIn,
  };
}

const titleCase = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export function fromCandidate(c: BCandidate): Recommendation {
  return {
    place_id: c.place_id,
    name: c.name,
    category: c.cuisine ? titleCase(c.cuisine) : "Business",
    location: { lat: c.location.lat, lng: c.location.lng },
    rating: c.rating,
    detour_seconds: c.detour_seconds,
    inspection_grade: c.inspection_grade,
    inspection_date: c.inspection_date,
    is_known_chain: c.is_known_chain,
    municipal_data_available: c.municipal_data_available,
    why: "",
    sources: [{ name: c.source === "simulated" ? "Simulated by the backend" : c.source, as_of: null }],
  };
}

// One trip at a time, like the backend's in-memory store.
const trip = { id: null as string | null, base: null as Route | null, route: null as Route | null, lastCandidates: new Map<string, Recommendation>() };

function buildLine(origin: LatLng, stops: LatLng[], destination: LatLng): LatLng[] {
  return [origin, ...stops, destination];
}

/** Rebuilds the drawn route from the backend's confirmed stops. Geometry is straight lines until routing exists. */
function routeWith(stops: BCandidate[], backendSteps: string[] = []): Route {
  const base = trip.base!;
  const line = buildLine(base.origin.location, stops.map((s) => s.location), base.destination.location);
  const distance = lineLengthM(line);
  const detours = stops.reduce((sum, s) => sum + (s.detour_seconds ?? 0), 0);
  const steps = backendSteps.length
    ? backendSteps.map((text, i) => ({ instruction: text, maneuver: maneuverFrom(text), distance_m: 0, duration_s: 0, location: line[Math.min(i, line.length - 1)] }))
    : base.steps;
  return {
    ...base,
    stops: stops.map((s) => ({ place_id: s.place_id, name: s.name, location: s.location })),
    polyline: line,
    distance_m: distance,
    duration_s: base.duration_s + detours,
    steps,
  };
}

export const liveApi = {
  async route(req: RouteRequest): Promise<Route> {
    const origin =
      typeof req.origin === "string"
        ? findPlace(req.origin)
        : { name: "Your location", location: req.origin };
    if (!origin) throw new ApiError(`I can't find "${req.origin}" yet. Try: ${KNOWN_PLACES.slice(0, 4).map((p) => p.name).join(", ")}.`);
    const dest = findPlace(req.destination);
    if (!dest) throw new ApiError(`I can't look up "${req.destination}" yet (address lookup isn't connected). Try: ${KNOWN_PLACES.slice(0, 5).map((p) => p.name).join(", ")}.`);
    const straight = distanceM(origin.location, dest.location);
    const line = [origin.location, dest.location];
    trip.id = null; // a new walk is a new trip on the backend
    trip.lastCandidates.clear();
    trip.base = {
      route_id: `live-${Date.now()}`,
      origin: { label: origin.name, location: origin.location },
      destination: { label: dest.name, location: dest.location },
      stops: [],
      polyline: line,
      distance_m: straight,
      duration_s: Math.round((straight * 1.25) / WALK_M_PER_S), // street grid is longer than a straight line
      steps: [
        { instruction: `Walk toward ${dest.name}`, maneuver: "depart", distance_m: straight, duration_s: 0, location: origin.location },
        { instruction: `Arrive at ${dest.name}`, maneuver: "arrive", distance_m: 0, duration_s: 0, location: dest.location },
      ],
      source: "Straight line, estimated time (no route service yet)",
      as_of: new Date().toISOString(),
      simulated: true,
    };
    trip.route = trip.base;
    return trip.base;
  },

  async ask(req: AskRequest & { optedIn?: boolean }): Promise<AskResponse> {
    if (!trip.base) throw new ApiError("Plan a walk first.");
    const message = req.preferences.avoid ? `${req.message} (avoid: ${req.preferences.avoid})` : req.message;
    const res = await call<BChatResponse>("POST", "/chat", {
      message,
      trip_id: trip.id,
      origin: trip.base.origin.location,
      destination: trip.base.destination.location,
      preferences: toBackendPrefs(req.preferences, req.optedIn),
    });
    trip.id = res.trip_id;
    const recommendations = res.candidates.map(fromCandidate);
    if (res.pending && !recommendations.some((r) => r.place_id === res.pending!.candidate.place_id)) {
      const known = trip.lastCandidates.get(res.pending.candidate.place_id);
      recommendations.push(known ?? fromCandidate(res.pending.candidate));
    }
    recommendations.forEach((r) => trip.lastCandidates.set(r.place_id, r));
    return {
      reply: res.reply,
      recommendations,
      chains_skipped: 0,
      ui: res.ui,
      pending: res.pending ? { proposal_id: res.pending.proposal_id, place_id: res.pending.candidate.place_id } : null,
      simulated: res.candidates.every((c) => c.source === "simulated"),
    };
  },

  async confirmStop(req: ConfirmStopRequest): Promise<ConfirmStopResponse> {
    if (!trip.id || !req.proposal_id) throw new ApiError("Ask the agent to add the stop first.");
    const r = await call<BRoute>("POST", `/trips/${trip.id}/confirm`, { proposal_id: req.proposal_id, accept: true });
    trip.route = routeWith(r.stops, r.steps);
    return { route: trip.route };
  },

  async declineStop(req: DeclineStopRequest): Promise<void> {
    if (!trip.id) return;
    await call<BRoute>("POST", `/trips/${trip.id}/confirm`, { proposal_id: req.proposal_id, accept: false });
  },

  async removeStop(_req: RemoveStopRequest): Promise<ConfirmStopResponse> {
    throw new ApiError("Removing a stop isn't supported by the backend yet.");
  },

  async see(_req: SeeRequest): Promise<SeeResponse> {
    return {
      guidance: "",
      evidence: [],
      matches_route: false,
      step_index: _req.step_index,
      simulated: true,
    };
  },

  async discover(_req: DiscoverRequest): Promise<DiscoverResponse> {
    return { suggestion: null, reason: "Discover isn't connected to the backend yet (no endpoint for intelligence/discovery.py).", simulated: true };
  },
};

/** What works for real in live mode, so screens can say what isn't connected yet. */
export const LIVE_CAPABILITIES = {
  removeStop: false,
  stopsViaAgent: true,
  see: false,
  discover: false,
} as const;
