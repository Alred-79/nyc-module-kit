import pilotCatalog from './catalog.json';
export type SalesScenario = {
  average_ticket_usd: number;
  capture_percent: number;
  max_orders_per_hour: number;
};
export const defaultScenario: SalesScenario = {
  average_ticket_usd: 12,
  capture_percent: 0.5,
  max_orders_per_hour: 30,
};
export type Shift = {
  sales_scenario?: SalesScenario;
  area: string;
  latitude?: number | null;
  longitude?: number | null;
  radius_m: number;
  date: string;
  start_time: string;
  end_time: string;
  cuisine: string;
  menu: string;
  price_band: string;
  vehicle: string;
  permit_borough: string;
  permit_category: string;
  service_hours?: string;
};
export type Finding = {
  code: string;
  text: string;
  confirmed: boolean;
  answers: Record<string, string>;
  date?: string;
  upload_id?: string;
};
export type Evidence = {
  id: string;
  source: string;
  url: string | null;
  observed_at: string | null;
  retrieved_at: string;
  scope: string;
  section?: string;
  kind: string;
  freshness: string;
};
export type Candidate = {
  discovery_source?: string;
  distance_m?: number;
  routes?: string[];
  health?: {
    score: number | null;
    label: string;
    status: string;
    basis: string;
    coverage: number;
    evidence_ids: string[];
  };
  sales_estimate?: {
    gross_usd_per_minute: number | null;
    estimated_orders_per_hour: number | null;
    status: string;
    signal: string | null;
    source_window: string | null;
    assumptions: SalesScenario;
    quality: string;
    reason: string;
    signal_count?: number | null;
    signal_per_hour?: number | null;
    window_hours?: number | null;
    capacity_limited?: boolean;
    evidence_ids: string[];
  };
  id: string;
  name: string;
  street: string;
  latitude: number;
  longitude: number;
  legal_status: string;
  ranking_status: string;
  score: number | null;
  score_coverage: number;
  components: Record<string, number | null>;
  raw: Record<string, unknown>;
  restrictions: string[];
  gaps: string[];
  evidence_ids: string[];
  summary: string;
  field_evidence?: Record<string, string>;
  restriction_evidence_ids?: string[];
};
export type PlannerSource = {
  source: 'bedrock' | 'fixture' | 'fallback' | 'rules';
  model_id?: string;
  region?: string;
  request_id?: string;
};
type BaseReport = {
  narrative?: string;
  planner?: PlannerSource;
  id: string;
  created_at: string;
  evidence: Evidence[];
  mode: string;
};
export type Plan = BaseReport & {
  kind: 'recommendation';
  summary: string;
  candidates: Candidate[];
  score_version: string;
  transit_now?: {
    status: 'current' | 'unavailable';
    source: string;
    source_url: string;
    observed_at: string | null;
    retrieved_at: string | null;
    by_candidate: Record<string, Array<{ text: string; routes: string[] }>>;
  };
  discovery?: {
    status: string;
    source: string;
    source_url: string;
    retrieved_at: string;
    center: { latitude: number; longitude: number };
    radius_m: number;
    detail: string;
  };
  shift: Shift;
  request: Shift;
};
export type Checklist = BaseReport & {
  kind: 'compliance';
  code: string;
  issue: string;
  possible_causes?: string[];
  questions: { id: string; text: string }[];
  items: {
    id: string;
    text: string;
    complete: boolean;
    evidence_ids: string[];
  }[];
  gaps: string[];
  status: string;
  request: Finding;
};
export type Report = Plan | Checklist;
export type Summary = {
  id: string;
  kind: Report['kind'];
  created_at: string;
  request: Shift | Finding;
};
export type Profile = Pick<
  Shift,
  | 'cuisine'
  | 'menu'
  | 'price_band'
  | 'vehicle'
  | 'permit_borough'
  | 'permit_category'
  | 'service_hours'
>;

export const demoShift: Shift = {
  area: 'Midtown',
  radius_m: 1000,
  date: '2026-12-08',
  start_time: '12:00',
  end_time: '14:00',
  cuisine: 'Vegetarian',
  menu: 'Vegetarian bowls',
  price_band: '$10–15',
  vehicle: 'Truck',
  permit_borough: 'All boroughs',
  permit_category: 'Mobile food vending',
  service_hours: '11:00–15:00',
};
export const catalog = pilotCatalog.filter((p) => p.area === 'Midtown');

export function quickStartShift(
  live: boolean,
  profile?: Profile | null
): Shift {
  const [year, month, day] = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'America/New_York',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  })
    .format()
    .split('-')
    .map(Number);
  const tomorrow = new Date(Date.UTC(year, month - 1, day + 1))
    .toISOString()
    .slice(0, 10);
  return {
    ...demoShift,
    ...(profile?.cuisine ? profile : {}),
    date: live ? tomorrow : demoShift.date,
    sales_scenario: defaultScenario,
  };
}
