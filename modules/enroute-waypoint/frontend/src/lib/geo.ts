import type { LatLng, RouteStep } from "../api/types";

const EARTH_RADIUS_M = 6_371_000;
const rad = (d: number) => (d * Math.PI) / 180;

/** Great-circle distance in metres. */
export function distanceM(a: LatLng, b: LatLng): number {
  const dLat = rad(b.lat - a.lat);
  const dLng = rad(b.lng - a.lng);
  const h =
    Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function lineLengthM(line: LatLng[]): number {
  let total = 0;
  for (let i = 1; i < line.length; i++) total += distanceM(line[i - 1], line[i]);
  return total;
}

/** The point `metres` along a polyline (clamped to its ends). Used by simulated walking. */
export function pointAlong(line: LatLng[], metres: number): LatLng {
  if (line.length === 0) throw new Error("empty line");
  if (metres <= 0) return line[0];
  let left = metres;
  for (let i = 1; i < line.length; i++) {
    const seg = distanceM(line[i - 1], line[i]);
    if (left <= seg && seg > 0) {
      const t = left / seg;
      return {
        lat: line[i - 1].lat + (line[i].lat - line[i - 1].lat) * t,
        lng: line[i - 1].lng + (line[i].lng - line[i - 1].lng) * t,
      };
    }
    left -= seg;
  }
  return line[line.length - 1];
}

/**
 * Index of the next step the walker has not reached yet.
 * A step counts as reached once the walker is within `reachedM` of its start.
 */
export function nextStepIndex(steps: RouteStep[], position: LatLng | null, reachedM = 25): number {
  if (!position || steps.length === 0) return 0;
  let nearest = 0;
  let best = Infinity;
  steps.forEach((step, i) => {
    const d = distanceM(position, step.location);
    if (d < best) {
      best = d;
      nearest = i;
    }
  });
  // If we are standing on the nearest step's start, the instruction to show is that one;
  // once we are past it (closer to the following step's segment), move on.
  if (best <= reachedM) return nearest;
  const following = steps[nearest + 1];
  if (following && distanceM(position, following.location) < distanceM(steps[nearest].location, following.location)) {
    return nearest + 1;
  }
  return nearest;
}
