// Elevators, elevator reports and step-free subway trips (backend/elevator_api.py, docs/elevators.md).
// Shapes are the backend's own; the screens show MTA text exactly as the backend sends it.
import { call } from "./live";
import fixtures from "./fixtures/subway.json";

/** Every elevator and trip answer comes wrapped like this. answer is "UNKNOWN" when the data can't support one. */
export type Reply<T> = { answer: T | "UNKNOWN"; reason: string; as_of: string | null; evidence: Evidence[]; status: string };
export type Evidence = {
  kind: string;
  place: Record<string, unknown>;
  value: unknown;
  source: string;
  known_at?: string | null;
  fetched_at?: string | null;
};

export type RiderReport = { report_id: string; state: string; seen: string; label: string };
export type ElevatorRow = {
  equipment_id: string;
  station: string;
  serving: string;
  lines: string;
  /** The MTA's position, verbatim, e.g. "no outage listed, as of 14:21". Never rewritten as "working". */
  mta: string;
  /** Raw MTA feed rows for this elevator, unaltered. */
  mta_rows: Record<string, string>[];
  reports: RiderReport[];
  alternative_from_mta: string | null;
};

export type IntakeField = { value: string; quote: string | null };
export type IntakeChoice = { equipment_id: string; station: string; serving: string };
export type IntakeDraft = {
  draft: {
    kind: string;
    subject_key: { type: string; value: string };
    claim: { field: string; value: string };
    observed_at: string;
    channel: string;
    media_hash: string | null;
    parse_confidence: number;
    state: string;
  };
  fields: Record<string, IntakeField>;
  missing: string[];
  choices: IntakeChoice[];
};

export type ReportResult = {
  report: { report_id: string; state: string; observed_at: string; expires_at: string; channel: string; subject_key: { value: string } };
  verification: {
    result: "verified" | "contradicted" | "unverifiable" | string;
    official_status: "agrees" | "disagrees" | "silent" | string;
    explanation: string;
    sources: { name: string; dataset_id: string; row_ref: string | null; as_of: string | null }[];
    score: { replay_precision: number; replay_recall: number; n_cases: number } | null;
  };
  sandbox: { used: boolean; note: string };
};

export type TransitLeg = { mode: string; route: string; from: string; to: string; depart: string; arrive: string };
export type Replan = {
  proposal_id: string;
  why: string;
  found: boolean;
  version: number;
  start: string | null;
  end: string | null;
  legs: TransitLeg[];
  label: string;
  note?: string;
};
export type TransitTrip = {
  trip_id: string;
  version: number;
  origin: string;
  destination: string;
  arrive_by: string;
  step_free: boolean;
  start: string;
  end: string;
  legs: TransitLeg[];
  /** "candidate step-free route" for step-free trips; the app never says "safe". */
  label: string;
  status: string;
  state: string;
  checks: { source_id: string; status: "ok" | "warn" | "block" | string; as_of: string; note?: string }[];
  /** A proposed new plan. The trip changes only if the person taps Accept. */
  replan: Replan | null;
  replayed_data?: boolean;
};

export type IntakeRequest = { text?: string; photo?: string; kind?: "elevator_out" };
export type ReportRequest = {
  equipment_id: string;
  session_id: string;
  observed_at?: string;
  channel: "web" | "text" | "voice" | "photo";
  media_hash?: string | null;
  parse_confidence?: number;
};
export type TripRequest = { origin: string; destination: string; arrive_by: string; step_free: boolean; session_id?: string };

const live = {
  elevators: (station: string) => call<Reply<ElevatorRow[]>>("GET", `/elevators?station=${encodeURIComponent(station)}`),
  intake: (req: IntakeRequest) => call<Reply<IntakeDraft>>("POST", "/intake", req),
  report: (req: ReportRequest) => call<ReportResult>("POST", "/reports", req),
  saveTrip: (req: TripRequest) => call<Reply<TransitTrip>>("POST", "/transit-trips", req),
  getTrip: (id: string) => call<TransitTrip>("GET", `/transit-trips/${encodeURIComponent(id)}`),
  decide: (id: string, proposal_id: string, accept: boolean) =>
    call<TransitTrip>("POST", `/transit-trips/${encodeURIComponent(id)}/confirm`, { proposal_id, accept }),
};

// --- mock: real replies recorded from the backend on saved MTA data (fixtures/subway.json) ---------

type Fixtures = typeof fixtures;
const fx = fixtures as unknown as Record<keyof Fixtures, unknown>;
const clone = <T,>(x: unknown): T => JSON.parse(JSON.stringify(x)) as T;
const wait = <T,>(v: T, ms = 400) => new Promise<T>((r) => setTimeout(() => r(v), ms));

/** The mock's memory: riders per elevator and the saved trip's decision. */
const mockState = { riders: new Map<string, Set<string>>(), decided: null as null | "accepted" | "refused" };

export function resetMock() {
  mockState.riders.clear();
  mockState.decided = null;
}

const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");

function verifiedRiders(equipment: string) {
  return mockState.riders.get(equipment)?.size ?? 0;
}

const mock: typeof live = {
  async elevators(station) {
    const n = norm(station);
    if (n.startsWith("kingshwy")) return wait(clone(fx.elevators_kings_hwy));
    if (n.startsWith("jayst")) {
      const reply = clone<Reply<ElevatorRow[]>>(fx.elevators_jay);
      if (Array.isArray(reply.answer)) {
        const keep = verifiedRiders("EL708");
        for (const row of reply.answer) if (row.equipment_id === "EL708") row.reports = row.reports.slice(0, keep);
      }
      return wait(reply);
    }
    return wait(clone(fx.elevators_unknown));
  },
  async intake(req) {
    if (req.photo) {
      const r = clone<Reply<IntakeDraft>>(fx.intake_jay_el708);
      if (r.answer !== "UNKNOWN") Object.assign(r.answer.draft, { channel: "photo", media_hash: "sha256:simulated-photo", parse_confidence: 0.7 });
      return wait(r, 900);
    }
    const t = norm(req.text ?? "");
    if (t.includes("kingshwy") || t.includes("kingshighway")) return wait(clone(fx.intake_kings_hwy));
    if (t.includes("el708") || t.includes("jayst")) return wait(clone(fx.intake_jay_el708));
    return wait(clone(fx.intake_vague));
  },
  async report(req) {
    const set = mockState.riders.get(req.equipment_id) ?? new Set<string>();
    set.add(req.session_id + ":" + set.size); // each tap counts as a separate rider in the demo
    mockState.riders.set(req.equipment_id, set);
    const r = clone<ReportResult>(set.size >= 2 ? fx.report_second : fx.report_first);
    r.report.subject_key.value = req.equipment_id;
    return wait(r, 700);
  },
  async saveTrip(req) {
    mockState.decided = null;
    const fits = norm(req.origin).startsWith("jayst") && norm(req.destination).startsWith("kingshwy") && req.step_free;
    return wait(clone(fits ? fx.transit_saved : fx.transit_unknown), 700);
  },
  async getTrip() {
    if (mockState.decided === "accepted") return wait(clone(fx.transit_accepted));
    const saved = clone<Reply<TransitTrip>>(fx.transit_saved).answer as TransitTrip;
    if (verifiedRiders("EL708") < 2) return wait(saved);
    const atRisk = clone<TransitTrip>(fx.transit_at_risk);
    if (mockState.decided === "refused") atRisk.replan = null;
    return wait(atRisk);
  },
  async decide(id, _proposal, accept) {
    mockState.decided = accept ? "accepted" : "refused";
    return mock.getTrip(id);
  },
};

export const SUBWAY_MODE: "mock" | "live" = import.meta.env.VITE_API_MODE === "live" ? "live" : "mock";
export const subwayApi = SUBWAY_MODE === "live" ? live : mock;
export const mockSubway = mock;
