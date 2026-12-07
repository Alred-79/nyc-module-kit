// Canned responses so the frontend runs with no backend and no keys.
// Every business here is FICTIONAL and every response says simulated: true,
// so nothing in a demo can be mistaken for a real rating or inspection.
import type {
  AskRequest,
  AskResponse,
  ConfirmStopRequest,
  ConfirmStopResponse,
  RemoveStopRequest,
  DiscoverRequest,
  DiscoverResponse,
  LatLng,
  Recommendation,
  Route,
  RouteRequest,
  SeeRequest,
  SeeResponse,
} from "./types";
import { lineLengthM } from "../lib/geo";
import { detourKey, parseDetourLimit } from "../lib/format";
import { CLARIFY, isVague, planUi } from "../genui/planner";

const WALK_M_PER_S = 1.3;
const AS_OF = "2026-12-06T09:00:00-05:00";
const INSPECTIONS = { name: "Simulated NYC restaurant inspections", as_of: "2026-12-01" };

export const SIM_ORIGIN = { label: "Union Square (simulated)", location: { lat: 40.7359, lng: -73.9911 } };
const SIM_DEST = { label: "Tompkins Square Park (simulated)", location: { lat: 40.7265, lng: -73.9818 } };

const BASE_LINE: LatLng[] = [
  { lat: 40.7359, lng: -73.9911 },
  { lat: 40.7347, lng: -73.9897 },
  { lat: 40.7331, lng: -73.9862 },
  { lat: 40.7318, lng: -73.9832 },
  { lat: 40.7302, lng: -73.9806 },
  { lat: 40.7288, lng: -73.9816 },
  { lat: 40.7272, lng: -73.9826 },
  { lat: 40.7265, lng: -73.9818 },
];

function steps(line: LatLng[]): Route["steps"] {
  return [
    { instruction: "Head southeast on E 14th St", maneuver: "depart", distance_m: 420, duration_s: 320, location: line[0] },
    { instruction: "Continue straight on E 14th St past 1st Ave", maneuver: "straight", distance_m: 380, duration_s: 290, location: line[3] },
    { instruction: "Turn right onto Avenue A", maneuver: "right", distance_m: 400, duration_s: 310, location: line[4] },
    { instruction: "Turn left into Tompkins Square Park", maneuver: "left", distance_m: 90, duration_s: 70, location: line[6] },
    { instruction: "Arrive at Tompkins Square Park", maneuver: "arrive", distance_m: 0, duration_s: 0, location: line[line.length - 1] },
  ];
}

function makeRoute(line: LatLng[], extra: Partial<Route> = {}): Route {
  const distance = lineLengthM(line);
  return {
    route_id: "sim-route-1",
    origin: SIM_ORIGIN,
    destination: SIM_DEST,
    stops: [],
    polyline: line,
    distance_m: distance,
    duration_s: Math.round(distance / WALK_M_PER_S),
    steps: steps(line),
    source: "Simulated walking route",
    as_of: AS_OF,
    simulated: true,
    ...extra,
  };
}

const rec = (r: Omit<Recommendation, "sources" | "is_known_chain"> & { is_known_chain?: boolean }): Recommendation => ({
  is_known_chain: false,
  sources: r.municipal_data_available ? [INSPECTIONS, { name: "Simulated places provider", as_of: AS_OF }] : [{ name: "Simulated places provider", as_of: AS_OF }],
  ...r,
});

const CATALOG: Record<string, Recommendation[]> = {
  thai: [
    rec({ place_id: "sim-thai-1", name: "Sample Thai Kitchen", category: "Thai restaurant", location: { lat: 40.7324, lng: -73.9851 }, rating: 4.6, detour_seconds: 110, inspection_grade: "A", inspection_date: "2026-10-14", municipal_data_available: true, why: "Independent, on E 14th St, almost no extra walking." }),
    rec({ place_id: "sim-thai-2", name: "Example Noodle Bar", category: "Thai restaurant", location: { lat: 40.7296, lng: -73.9839 }, rating: 4.4, detour_seconds: 240, inspection_grade: "A", inspection_date: "2026-08-02", municipal_data_available: true, why: "Small family-run spot one block off Avenue A." }),
    rec({ place_id: "sim-thai-3", name: "Demo Street Eats", category: "Thai restaurant", location: { lat: 40.7281, lng: -73.9795 }, rating: null, detour_seconds: 290, inspection_grade: null, inspection_date: null, municipal_data_available: false, why: "New opening; no city inspection on file yet." }),
  ],
  coffee: [
    rec({ place_id: "sim-cafe-1", name: "Sample Roasters", category: "Independent café", location: { lat: 40.7336, lng: -73.9872 }, rating: 4.7, detour_seconds: 60, inspection_grade: "A", inspection_date: "2026-11-03", municipal_data_available: true, why: "Roasts in house, right on your route." }),
    rec({ place_id: "sim-cafe-2", name: "Example Espresso Co-op", category: "Independent café", location: { lat: 40.7306, lng: -73.9826 }, rating: 4.5, detour_seconds: 180, inspection_grade: "B", inspection_date: "2026-09-21", municipal_data_available: true, why: "Worker-owned, quiet seating." }),
  ],
  pizza: [
    rec({ place_id: "sim-pizza-1", name: "Sample Slice Shop", category: "Pizza", location: { lat: 40.7311, lng: -73.9817 }, rating: 4.5, detour_seconds: 90, inspection_grade: "A", inspection_date: "2026-07-30", municipal_data_available: true, why: "Classic slices near 14th St and Avenue A." }),
  ],
  books: [
    rec({ place_id: "sim-books-1", name: "Example Used Books", category: "Independent bookstore", location: { lat: 40.7290, lng: -73.9832 }, rating: 4.8, detour_seconds: 150, inspection_grade: null, inspection_date: null, municipal_data_available: false, why: "Used and rare books; not a restaurant, so no inspection applies." }),
  ],
};

// One fictional chain, so the "hide known chains" preference has something to hide.
const CHAINS: Recommendation[] = [
  rec({ place_id: "sim-chain-1", name: "Sample Chain Express", category: "Fast casual chain", location: { lat: 40.7327, lng: -73.9858 }, rating: 3.9, detour_seconds: 45, inspection_grade: "A", inspection_date: "2026-09-09", municipal_data_available: true, is_known_chain: true, why: "Shown only because you turned off 'Hide known chains'." }),
];

function categoryFor(message: string): keyof typeof CATALOG {
  const m = message.toLowerCase();
  if (/(coffee|caf[eé]|espresso|latte)/.test(m)) return "coffee";
  if (/pizza/.test(m)) return "pizza";
  if (/(book|read)/.test(m)) return "books";
  return "thai";
}

let currentRoute = makeRoute(BASE_LINE);
const delay = <T,>(value: T, ms = 450) => new Promise<T>((resolve) => setTimeout(() => resolve(value), ms));

export const mockApi = {
  async route(req: RouteRequest): Promise<Route> {
    // Any destination maps to the one simulated walk; a typed start point keeps its words.
    const origin = typeof req.origin === "string" ? { ...SIM_ORIGIN, label: `${req.origin} (simulated)` } : SIM_ORIGIN;
    currentRoute = makeRoute(BASE_LINE, { origin });
    return delay(currentRoute);
  },

  async ask(req: AskRequest): Promise<AskResponse> {
    if (isVague(req.message)) {
      return delay({ reply: "What are you in the mood for?", recommendations: [], chains_skipped: 0, ui: CLARIFY, simulated: true }, 600);
    }
    const limit = req.max_detour_seconds ?? parseDetourLimit(req.message) ?? req.preferences.max_detour_seconds;
    const all = [...CATALOG[categoryFor(req.message)], ...(req.preferences.hide_known_chains ? [] : CHAINS)];
    const fits = all
      .filter((r) => detourKey(r) <= limit)
      .filter((r) => !currentRoute.stops.some((s) => s.place_id === r.place_id))
      .sort((a, b) => Number(a.is_known_chain) - Number(b.is_known_chain) || detourKey(a) - detourKey(b));
    const mins = Math.round(limit / 60);
    const skipped = req.preferences.hide_known_chains ? CHAINS.length : 0;
    const reply = fits.length
      ? `I found ${fits.length} option${fits.length > 1 ? "s" : ""} within ${mins} extra minutes.${skipped ? ` I left out ${skipped} known chain.` : ""}`
      : `Nothing fits within ${mins} extra minutes. Try a longer detour?`;
    const recommendations = fits.slice(0, 3);
    return delay({ reply, recommendations, chains_skipped: skipped, ui: planUi(req.message, recommendations, limit), simulated: true }, 700);
  },

  async confirmStop(req: ConfirmStopRequest): Promise<ConfirmStopResponse> {
    const place = Object.values(CATALOG).flat().find((r) => r.place_id === req.place_id);
    if (!place) throw new Error("Unknown place");
    // Insert the stop at the closest vertex so the line visibly bends through it.
    const line = [...currentRoute.polyline];
    let at = 1;
    let best = Infinity;
    line.forEach((p, i) => {
      const d = Math.hypot(p.lat - place.location.lat, p.lng - place.location.lng);
      if (d < best && i > 0) {
        best = d;
        at = i;
      }
    });
    line.splice(at, 0, place.location);
    const stops = [...currentRoute.stops, { place_id: place.place_id, name: place.name, location: place.location }];
    currentRoute = makeRoute(line, { origin: currentRoute.origin, stops, duration_s: currentRoute.duration_s + (place.detour_seconds ?? 0) });
    return delay({ route: currentRoute });
  },

  async removeStop(req: RemoveStopRequest): Promise<ConfirmStopResponse> {
    const stops = currentRoute.stops.filter((s) => s.place_id !== req.place_id);
    const removed = Object.values(CATALOG).flat().find((r) => r.place_id === req.place_id);
    const line = currentRoute.polyline.filter((p) => !(removed && p.lat === removed.location.lat && p.lng === removed.location.lng));
    currentRoute = makeRoute(line, {
      origin: currentRoute.origin,
      stops,
      duration_s: currentRoute.duration_s - (removed?.detour_seconds ?? 0),
    });
    return delay({ route: currentRoute }, 300);
  },

  async see(req: SeeRequest): Promise<SeeResponse> {
    const step = currentRoute.steps[req.step_index] ?? currentRoute.steps[0];
    return delay(
      {
        guidance: `This is a simulated answer; the backend will read your photo. Your next verified step is: ${step.instruction}.`,
        description: "This looks like a street corner (simulated).",
        evidence: ["(simulated) street sign: E 14 St", "(simulated) storefront awning"],
        matches_route: true,
        step_index: req.step_index,
        simulated: true,
      },
      900,
    );
  },

  async discover(req: DiscoverRequest): Promise<DiscoverResponse> {
    const pool = [...CATALOG.books, ...CATALOG.coffee].filter(
      (r) => !req.already_suggested.includes(r.place_id) && detourKey(r) <= req.preferences.max_detour_seconds,
    );
    const suggestion = pool[0] ?? null;
    return delay({
      suggestion,
      reason: suggestion ? "You're heading toward a bookstore-friendly block." : "Nothing new nearby that fits your detour limit.",
      simulated: true,
    });
  },
};
