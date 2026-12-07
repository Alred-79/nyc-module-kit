import type { Maneuver, Recommendation } from "../api/types";

export function formatDuration(seconds: number): string {
  const mins = Math.round(seconds / 60);
  if (mins < 1) return "under 1 min";
  if (mins < 60) return `${mins} min`;
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}

export function formatDistance(metres: number): string {
  if (metres < 1000) return `${Math.round(metres / 10) * 10} m`;
  return `${(metres / 1000).toFixed(1)} km`;
}

/** For sorting: an unknown detour goes last, never first. */
export const detourKey = (r: { detour_seconds: number | null }): number => r.detour_seconds ?? Number.POSITIVE_INFINITY;

export function formatDetour(seconds: number | null): string {
  if (seconds === null) return "Detour time unknown";
  if (seconds <= 30) return "No extra time";
  return `+${formatDuration(seconds)} detour`;
}

/** Inspection line for a card. Missing city data is said plainly, never shown as a grade. */
export function inspectionLabel(rec: Pick<Recommendation, "municipal_data_available" | "inspection_grade" | "inspection_date">): string {
  if (!rec.municipal_data_available) return "No city inspection record found";
  const grade = rec.inspection_grade ? `Grade ${rec.inspection_grade}` : "Not yet graded";
  const date = rec.inspection_date ? `, inspected ${formatDate(rec.inspection_date)}` : ", date unknown";
  return grade + date;
}

export function formatDate(iso: string): string {
  const d = new Date(iso.length === 10 ? iso + "T12:00:00" : iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

export function formatAsOf(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: false });
}

/** Arrow rotation in degrees for a maneuver, derived only from the verified route step. */
export function maneuverRotation(m: Maneuver): number {
  switch (m) {
    case "left":
      return -90;
    case "slight_left":
      return -45;
    case "right":
      return 90;
    case "slight_right":
      return 45;
    default:
      return 0;
  }
}

/** Reads "5 minute", "5 min", "five minutes" from a request; null when none is said. */
export function parseDetourLimit(message: string): number | null {
  const words: Record<string, number> = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, fifteen: 15 };
  const m = message.toLowerCase().match(/(\d+|one|two|three|four|five|six|seven|eight|nine|ten|fifteen)[\s-]*(?:minutes?|mins?)\b/);
  if (!m) return null;
  const n = /\d/.test(m[1]) ? Number(m[1]) : words[m[1]];
  return n * 60;
}
