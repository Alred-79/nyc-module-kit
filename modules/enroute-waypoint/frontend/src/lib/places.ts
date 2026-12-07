import type { LatLng, Maneuver } from "../api/types";

/**
 * A few well-known public places, so typed start points and destinations work before the
 * owner's address lookup is connected. Matching ignores case and extra words.
 */
export const KNOWN_PLACES: { name: string; aliases: string[]; location: LatLng }[] = [
  { name: "Union Square", aliases: ["union sq", "14 st", "14th st union square"], location: { lat: 40.7359, lng: -73.9911 } },
  { name: "Tompkins Square Park", aliases: ["tompkins"], location: { lat: 40.7265, lng: -73.9818 } },
  { name: "Washington Square Park", aliases: ["washington square", "wsp", "nyu"], location: { lat: 40.7308, lng: -73.9973 } },
  { name: "Madison Square Park", aliases: ["madison square", "flatiron"], location: { lat: 40.742, lng: -73.9877 } },
  { name: "Bryant Park", aliases: ["bryant"], location: { lat: 40.7536, lng: -73.9832 } },
  { name: "Grand Central", aliases: ["grand central terminal"], location: { lat: 40.7527, lng: -73.9772 } },
  { name: "Times Square", aliases: ["times sq"], location: { lat: 40.758, lng: -73.9855 } },
  { name: "Columbus Circle", aliases: ["columbus"], location: { lat: 40.7681, lng: -73.9819 } },
];

const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9 ]/g, " ").replace(/\s+/g, " ").trim();

export function findPlace(text: string): { name: string; location: LatLng } | null {
  const q = norm(text);
  if (!q) return null;
  for (const p of KNOWN_PLACES) {
    const names = [p.name, ...p.aliases].map(norm);
    if (names.some((n) => q === n || q.includes(n) || (q.length >= 4 && n.startsWith(q)))) return { name: p.name, location: p.location };
  }
  return null;
}

/** Reads the turn direction out of a plain step such as "Turn right on E 23rd St". */
export function maneuverFrom(text: string): Maneuver {
  const t = text.toLowerCase();
  if (/arriv/.test(t)) return "arrive";
  if (/slight(ly)? left|bear left|keep left/.test(t)) return "slight_left";
  if (/slight(ly)? right|bear right|keep right/.test(t)) return "slight_right";
  if (/\bleft\b/.test(t)) return "left";
  if (/\bright\b/.test(t)) return "right";
  if (/^(head|start|depart)/.test(t)) return "depart";
  return "straight";
}
