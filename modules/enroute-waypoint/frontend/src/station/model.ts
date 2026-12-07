// The station layer's data, built from an /elevators reply. Shared by the 2D and text versions
// (and later the owner's 3D card shell). Pure functions, so it can be snapshot-tested.
import type { ElevatorRow, Evidence, Reply } from "../api/subway";

/** plan/SHARED.md LayerSpec. */
export type LayerSpec = {
  id: string;
  owner_team: "enroute" | "borough-buddy" | "deadlines" | "home-housing" | "owner";
  kind: "extrusion" | "pins" | "polygon" | "heat_by_floor" | "route_line";
  source_tool: string;
  legend: { key: ElevatorStatus; label: string; color: string }[];
};

/** What the app may say about one elevator. There is deliberately no "working" status. */
export type ElevatorStatus = "outage_listed" | "report_verified" | "report_unconfirmed" | "report_contradicted" | "no_outage_listed";

export const LEGEND: LayerSpec["legend"] = [
  { key: "outage_listed", label: "MTA lists an outage", color: "#c62828" },
  { key: "report_verified", label: "Rider report checked: out", color: "#e2683c" },
  { key: "report_unconfirmed", label: "Rider report, not confirmed", color: "#e0a100" },
  { key: "report_contradicted", label: "Rider report contradicted", color: "#7b8794" },
  { key: "no_outage_listed", label: "No outage listed", color: "#9aa5a0" },
];

export const STATION_LAYER: LayerSpec = {
  id: "enroute.station-elevators",
  owner_team: "enroute",
  kind: "pins",
  source_tool: "station_card",
  legend: LEGEND,
};

export type Level = "street" | "mezzanine" | "platform" | "other";

export type ElevatorItem = {
  id: string;
  serving: string;
  lines: string;
  /** The MTA's words, unaltered ("no outage listed, as of 14:21"). */
  mta: string;
  mtaRows: Record<string, string>[];
  upcoming: Record<string, string>[];
  status: ElevatorStatus;
  reports: { state: string; label: string }[];
  from: Level;
  to: Level;
  /** For platforms: the direction or lines named in `serving`, e.g. "Coney Island-bound". */
  platformLabel: string | null;
};

export type StationModel = {
  station: string;
  asOf: string | null;
  reason: string;
  elevators: ElevatorItem[];
  /** Set when the backend answered UNKNOWN; the card then shows only this reason. */
  unknown: boolean;
};

export function levelOf(text: string): Level {
  const t = text.toLowerCase();
  if (/platform/.test(t)) return "platform";
  if (/mezzanine|concourse|fare control|passageway/.test(t)) return "mezzanine";
  if (/street|side of|corner|sidewalk|entrance|plaza|\bav\b|\bst\b|avenue/.test(t)) return "street";
  return "other";
}

/** "Mezzanine to Coney Island-bound platform." → from mezzanine to platform. */
export function levelsOf(serving: string): { from: Level; to: Level; platformLabel: string | null } {
  const [a, ...rest] = serving.replace(/\.$/, "").split(/\s+to\s+/i);
  const b = rest.join(" to ");
  const from = levelOf(a ?? "");
  const to = b ? levelOf(b) : "other";
  // The capitalised words just before "-bound": "Coney Island-bound", "Manhattan-bound".
  const bound = serving.match(/((?:[A-Z][\w.'’]*\s)*[A-Z][\w.'’]*-bound)/);
  return { from, to, platformLabel: bound ? bound[1] : null };
}

export function statusOf(row: ElevatorRow): ElevatorStatus {
  if (row.mta_rows.length > 0) return "outage_listed";
  const states = row.reports.map((r) => r.state);
  if (states.includes("verified")) return "report_verified";
  if (states.includes("unverifiable") || states.includes("draft") || states.includes("pending")) return "report_unconfirmed";
  if (states.includes("contradicted")) return "report_contradicted";
  return "no_outage_listed";
}

function upcomingFor(evidence: Evidence[], id: string): Record<string, string>[] {
  return evidence
    .filter((e) => e.kind === "elevator_outage" && (e.place as { elevator?: string }).elevator === id)
    .map((e) => e.value as Record<string, string>)
    .filter((v) => v && v.isupcomingoutage === "Y");
}

export function stationModel(station: string, reply: Reply<ElevatorRow[]>): StationModel {
  if (reply.answer === "UNKNOWN" || !Array.isArray(reply.answer)) {
    return { station, asOf: reply.as_of, reason: reply.reason, elevators: [], unknown: true };
  }
  const rows = reply.answer;
  return {
    station: rows[0]?.station ?? station,
    asOf: reply.as_of,
    reason: reply.reason,
    unknown: false,
    elevators: rows.map((row) => ({
      id: row.equipment_id,
      serving: row.serving,
      lines: row.lines,
      mta: row.mta,
      mtaRows: row.mta_rows,
      upcoming: upcomingFor(reply.evidence, row.equipment_id),
      status: statusOf(row),
      reports: row.reports.map((r) => ({ state: r.state, label: r.label })),
      ...levelsOf(row.serving),
    })),
  };
}

export const legendFor = (s: ElevatorStatus) => LEGEND.find((l) => l.key === s)!;

/** "2026-12-07T14:21:09-05:00" → "14:21" as written (the backend already gives New York time). */
export function hhmm(iso: string | null | undefined): string {
  const m = iso?.match(/T(\d{2}:\d{2})/);
  return m ? m[1] : "unknown time";
}
