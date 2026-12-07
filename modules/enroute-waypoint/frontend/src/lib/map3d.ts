import type { LatLng, Recommendation, Route } from "../api/types";

const M_PER_DEG_LAT = 111_320;

/** A small square (as a GeoJSON ring of [lng, lat]) centred on a point; `size` is the side in metres. */
export function squareAround(p: LatLng, size: number): [number, number][] {
  const dLat = size / 2 / M_PER_DEG_LAT;
  const dLng = size / 2 / (M_PER_DEG_LAT * Math.cos((p.lat * Math.PI) / 180));
  return [
    [p.lng - dLng, p.lat - dLat],
    [p.lng + dLng, p.lat - dLat],
    [p.lng + dLng, p.lat + dLat],
    [p.lng - dLng, p.lat + dLat],
    [p.lng - dLng, p.lat - dLat],
  ];
}

/** Compass bearing in degrees (0 = north, 90 = east) from a to b. */
export function bearingDeg(a: LatLng, b: LatLng): number {
  const r = Math.PI / 180;
  const y = Math.sin((b.lng - a.lng) * r) * Math.cos(b.lat * r);
  const x = Math.cos(a.lat * r) * Math.sin(b.lat * r) - Math.sin(a.lat * r) * Math.cos(b.lat * r) * Math.cos((b.lng - a.lng) * r);
  return ((Math.atan2(y, x) / r) + 360) % 360;
}

export const GRADE_COLOR: Record<string, string> = { A: "#2a6fdb", B: "#2e9e5b", C: "#e0a100" };
const NO_RECORD = "#9aa5a0";

/**
 * 3D columns: each place rises out of the map, coloured by its city inspection grade
 * (grey = no record), so the walker sees at a glance what's ahead and how it scored.
 * Height only marks the kind of point (destination, stop, suggestion); it encodes no score.
 */
export function columnFeatures(route: Route | null, recs: Recommendation[], focusedId: string | null): GeoJSON.FeatureCollection {
  const f = (p: LatLng, props: Record<string, unknown>, size: number): GeoJSON.Feature => ({
    type: "Feature",
    properties: props,
    geometry: { type: "Polygon", coordinates: [squareAround(p, size)] },
  });
  const out: GeoJSON.Feature[] = [];
  if (route) {
    out.push(f(route.destination.location, { kind: "dest", height: 60, color: "#0f3d2e" }, 26));
    route.stops.forEach((s) => out.push(f(s.location, { kind: "stop", id: s.place_id, height: 45, color: "#16794f" }, 22)));
  }
  recs.forEach((r) => {
    const graded = r.municipal_data_available && r.inspection_grade ? GRADE_COLOR[r.inspection_grade] ?? NO_RECORD : NO_RECORD;
    const focus = r.place_id === focusedId;
    out.push(f(r.location, { kind: focus ? "focus" : "rec", id: r.place_id, height: focus ? 55 : 35, color: focus ? "#e2683c" : graded }, focus ? 22 : 18));
  });
  return { type: "FeatureCollection", features: out };
}
