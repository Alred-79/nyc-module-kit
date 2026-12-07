// The app's own shapes. src/api/live.ts converts the backend's (backend/schemas.py,
// docs/api-contracts.md) into these, so screens don't change when the backend does.

export type LatLng = { lat: number; lng: number };

export type Place = { label: string; location: LatLng };

export type Maneuver =
  | "depart"
  | "straight"
  | "slight_left"
  | "left"
  | "slight_right"
  | "right"
  | "arrive";

/** One instruction from the routing provider. The app never invents these. */
export type RouteStep = {
  instruction: string;
  maneuver: Maneuver;
  distance_m: number;
  duration_s: number;
  /** Where the step starts. */
  location: LatLng;
};

export type Stop = { place_id: string; name: string; location: LatLng };

export type Route = {
  route_id: string;
  origin: Place;
  destination: Place;
  stops: Stop[];
  polyline: LatLng[];
  distance_m: number;
  duration_s: number;
  steps: RouteStep[];
  /** e.g. "Google Routes (walking)". */
  source: string;
  as_of: string;
  simulated: boolean;
};

export type SourceRef = { name: string; as_of: string | null };

export type Recommendation = {
  place_id: string;
  name: string;
  category: string;
  location: LatLng;
  /** null when the provider has no rating. Never filled in by the app. */
  rating: number | null;
  /** Extra walking time: time(origin→stop→destination) − time(origin→destination). null = unknown. */
  detour_seconds: number | null;
  inspection_grade: string | null;
  inspection_date: string | null;
  is_known_chain: boolean;
  municipal_data_available: boolean;
  /** One short line on why this fits the request; "" when the backend gives none. */
  why: string;
  sources: SourceRef[];
};

/** What the walker set in Preferences. Sent with every Ask and Discover call. */
export type Preferences = {
  /** Default detour limit when a request doesn't name one. */
  max_detour_seconds: number;
  /** true → known chains are left out (the default; the product favours independents). */
  hide_known_chains: boolean;
  /** e.g. ["thai", "coffee", "books"]. */
  likes: string[];
  /** Free text such as "vegetarian" or "no seafood". Sent as part of the request text. */
  avoid: string;
  /** Lowest inspection grade to show; maps to the backend's min_inspection_grade. */
  min_inspection_grade: "A" | "B" | null;
};

export type AskRequest = {
  route_id: string;
  message: string;
  location: LatLng | null;
  /** Limit named in this message, if any; otherwise preferences.max_detour_seconds applies. */
  max_detour_seconds: number | null;
  preferences: Preferences;
};

export type AskResponse = {
  reply: string;
  recommendations: Recommendation[];
  /** How many candidates were dropped as known chains (shown, not hidden). */
  chains_skipped: number;
  /**
   * Optional generative layout chosen by the agent (see src/genui/schema.ts and GENUI.md).
   * Untrusted: the app validates it and falls back to plain cards when it's missing or bad.
   */
  ui?: unknown;
  /** A stop the agent proposed with propose_stop; the app asks the walker before confirming. */
  pending?: { proposal_id: string; place_id: string } | null;
  simulated: boolean;
};

export type ConfirmStopRequest = { route_id: string; place_id: string; proposal_id?: string };
/** Answer "Not now" to a stop the agent proposed (backend: accept=false). */
export type DeclineStopRequest = { route_id: string; proposal_id: string };
export type ConfirmStopResponse = { route: Route };
export type RemoveStopRequest = { route_id: string; place_id: string };

export type SeeRequest = {
  route_id: string;
  step_index: number;
  /** JPEG data URL, longest side ≤ 1024 px, EXIF already stripped by re-encoding. */
  photo: string;
  location: LatLng | null;
  heading: number | null;
};

export type SeeResponse = {
  /** Contextual help tied to the verified step. */
  guidance: string;
  /** What the photo seems to show ("This looks like the Brooklyn Bridge."); never confirms a step. null = nothing. */
  description: string | null;
  /** What the model read in the photo, e.g. street signs or storefronts. */
  evidence: string[];
  /** false → the photo does not support guidance; the app falls back to the map. */
  matches_route: boolean;
  step_index: number;
  simulated: boolean;
};

export type DiscoverRequest = {
  route_id: string;
  location: LatLng;
  already_suggested: string[];
  preferences: Preferences;
};

export type DiscoverResponse = {
  suggestion: Recommendation | null;
  /** Plain words for the walker. */
  reason: string;
  /** The backend's reason code (docs/api-contracts.md, Discover), when it gave one. */
  code?: string | null;
  simulated: boolean;
};

/** origin: GPS fix, or the text the walker typed ("Union Square", "14 St station"). */
export type RouteRequest = { origin: LatLng | string; destination: string; preferences?: Preferences; optedIn?: boolean };
