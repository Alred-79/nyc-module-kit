import { describe, expect, it } from "vitest";
import { distanceM, lineLengthM, nextStepIndex, pointAlong } from "./geo";
import { decideDiscover, DEFAULT_GATE, initialGate, recordCheck, recordSuggestion } from "./discoverGate";
import { DEFAULT_PREFS, sanitizePrefs } from "./prefs";
import { mockApi } from "../api/mock";
import { formatDetour, inspectionLabel, maneuverRotation, parseDetourLimit } from "./format";
import { scaledSize } from "./image";
import type { RouteStep } from "../api/types";

const A = { lat: 40.7359, lng: -73.9911 };
const B = { lat: 40.7265, lng: -73.9818 };

describe("geo", () => {
  it("measures about 1.3 km from Union Square to Tompkins Square", () => {
    expect(distanceM(A, B)).toBeGreaterThan(1200);
    expect(distanceM(A, B)).toBeLessThan(1400);
  });
  it("walks along a line and clamps at the ends", () => {
    const line = [A, B];
    expect(pointAlong(line, -5)).toEqual(A);
    expect(pointAlong(line, 1e9)).toEqual(B);
    const mid = pointAlong(line, lineLengthM(line) / 2);
    expect(distanceM(mid, A)).toBeCloseTo(distanceM(mid, B), -1);
  });
  it("picks the next step from position", () => {
    const steps: RouteStep[] = [
      { instruction: "a", maneuver: "depart", distance_m: 0, duration_s: 0, location: A },
      { instruction: "b", maneuver: "arrive", distance_m: 0, duration_s: 0, location: B },
    ];
    expect(nextStepIndex(steps, null)).toBe(0);
    expect(nextStepIndex(steps, A)).toBe(0);
    expect(nextStepIndex(steps, pointAlong([A, B], 400))).toBe(1);
    expect(nextStepIndex(steps, B)).toBe(1);
  });
});

describe("discover gate (same rules as intelligence/triggers.py)", () => {
  const on = initialGate(true, true);
  it("never checks when not opted in or not navigating", () => {
    expect(decideDiscover(initialGate(false, true), A, 0).action).toBe("skip");
    expect(decideDiscover(initialGate(true, false), A, 0).action).toBe("skip");
  });
  it("only records a starting point on the first fix", () => {
    expect(decideDiscover(on, A, 0).action).toBe("baseline");
  });
  it("needs 200 m of walking since the last check", () => {
    const s = recordCheck(on, A);
    expect(decideDiscover(s, pointAlong([A, B], 150), 10).action).toBe("skip");
    expect(decideDiscover(s, pointAlong([A, B], 250), 10).action).toBe("check");
  });
  it("waits 2 minutes after a suggestion, however far the walk", () => {
    const s = recordSuggestion(recordCheck(on, A), 1000);
    expect(decideDiscover(s, B, 1000 + DEFAULT_GATE.cooldownSeconds - 1).action).toBe("skip");
    expect(decideDiscover(s, B, 1000 + DEFAULT_GATE.cooldownSeconds).action).toBe("check");
  });
  it("a check with no suggestion does not start the cooldown", () => {
    const s = recordCheck(recordCheck(on, A), B);
    expect(s.lastSuggestionTime).toBeNull();
  });
});

describe("preferences", () => {
  it("falls back to defaults for junk", () => {
    expect(sanitizePrefs(null)).toEqual(DEFAULT_PREFS);
    expect(sanitizePrefs("x")).toEqual(DEFAULT_PREFS);
  });
  it("clamps the detour and drops unknown likes", () => {
    const p = sanitizePrefs({ max_detour_seconds: 99999, likes: ["thai", "<script>"], hide_known_chains: false, avoid: "a".repeat(500) });
    expect(p.max_detour_seconds).toBe(900);
    expect(p.likes).toEqual(["thai"]);
    expect(p.hide_known_chains).toBe(false);
    expect(p.avoid.length).toBe(120);
    expect(sanitizePrefs({ max_detour_seconds: 5 }).max_detour_seconds).toBe(60);
  });
});

describe("mock backend honours the rules the UI promises", () => {
  it("hides chains unless asked, and returns at most 3 places within the limit", async () => {
    const route = await mockApi.route({ origin: "Union Square", destination: "x" });
    const hidden = await mockApi.ask({ route_id: route.route_id, message: "thai under 5 minutes", location: null, max_detour_seconds: 300, preferences: DEFAULT_PREFS });
    expect(hidden.recommendations.some((r) => r.is_known_chain)).toBe(false);
    expect(hidden.recommendations.length).toBeLessThanOrEqual(3);
    expect(hidden.recommendations.every((r) => (r.detour_seconds ?? Infinity) <= 300)).toBe(true);
    const shown = await mockApi.ask({ route_id: route.route_id, message: "coffee", location: null, max_detour_seconds: null, preferences: { ...DEFAULT_PREFS, hide_known_chains: false } });
    // Independents rank first, as in intelligence/candidates.py; the chain fills the last slot.
    expect(shown.recommendations.map((r) => r.is_known_chain)).toEqual([false, false, true]);
  });
  it("adds and removes a stop without changing the destination", async () => {
    const route = await mockApi.route({ origin: "Union Square", destination: "x" });
    const ask = await mockApi.ask({ route_id: route.route_id, message: "coffee", location: null, max_detour_seconds: null, preferences: DEFAULT_PREFS });
    const added = (await mockApi.confirmStop({ route_id: route.route_id, place_id: ask.recommendations[0].place_id })).route;
    expect(added.stops).toHaveLength(1);
    expect(added.duration_s).toBeGreaterThan(route.duration_s);
    expect(added.destination).toEqual(route.destination);
    const back = (await mockApi.removeStop({ route_id: route.route_id, place_id: ask.recommendations[0].place_id })).route;
    expect(back.stops).toHaveLength(0);
    expect(back.destination).toEqual(route.destination);
    expect(back.polyline).toHaveLength(route.polyline.length);
  });
  it("labels everything simulated", async () => {
    const route = await mockApi.route({ origin: "Union Square", destination: "x" });
    expect(route.simulated).toBe(true);
    expect(route.origin.label).toContain("simulated");
  });
});

describe("format", () => {
  it("reads detour limits from requests", () => {
    expect(parseDetourLimit("under 5 minutes extra")).toBe(300);
    expect(parseDetourLimit("five-minute detour")).toBe(300);
    expect(parseDetourLimit("pizza within 3 min")).toBe(180);
    expect(parseDetourLimit("any coffee")).toBeNull();
  });
  it("never shows a grade when city data is missing", () => {
    expect(inspectionLabel({ municipal_data_available: false, inspection_grade: "A", inspection_date: "2026-01-01" })).toBe(
      "No city inspection record found",
    );
    expect(inspectionLabel({ municipal_data_available: true, inspection_grade: null, inspection_date: null })).toBe(
      "Not yet graded, date unknown",
    );
  });
  it("formats detours and arrows", () => {
    expect(formatDetour(20)).toBe("No extra time");
    expect(formatDetour(240)).toBe("+4 min detour");
    expect(maneuverRotation("right")).toBe(90);
    expect(maneuverRotation("left")).toBe(-90);
  });
});

describe("image", () => {
  it("fits the longest side to 1024 px", () => {
    expect(scaledSize(4032, 3024)).toEqual({ width: 1024, height: 768 });
    expect(scaledSize(800, 600)).toEqual({ width: 800, height: 600 });
    expect(() => scaledSize(0, 10)).toThrow();
  });
});

import { bearingDeg, columnFeatures, squareAround } from "./map3d";
describe("3D helpers", () => {
  it("bearings point the right way", () => {
    const o = { lat: 40.73, lng: -73.99 };
    expect(Math.round(bearingDeg(o, { lat: 40.74, lng: -73.99 }))).toBe(0);
    expect(Math.round(bearingDeg(o, { lat: 40.73, lng: -73.98 }))).toBe(90);
    expect(Math.round(bearingDeg(o, { lat: 40.72, lng: -73.99 }))).toBe(180);
  });
  it("squares are about the size asked and closed", () => {
    const sq = squareAround({ lat: 40.73, lng: -73.99 }, 20);
    expect(sq).toHaveLength(5);
    expect(sq[0]).toEqual(sq[4]);
    const side = distanceM({ lat: sq[0][1], lng: sq[0][0] }, { lat: sq[1][1], lng: sq[1][0] });
    expect(side).toBeGreaterThan(19);
    expect(side).toBeLessThan(21);
  });
  it("colours columns by inspection grade and greys out missing records", async () => {
    const route = await mockApi.route({ origin: "Union Square", destination: "x" });
    const ask = await mockApi.ask({ route_id: route.route_id, message: "thai", location: null, max_detour_seconds: null, preferences: DEFAULT_PREFS });
    const cols = columnFeatures(route, ask.recommendations, null).features;
    const byId = (id: string) => cols.find((c) => c.properties?.id === id)?.properties?.color;
    expect(byId("sim-thai-1")).toBe("#2a6fdb");
    expect(byId("sim-thai-3")).toBe("#9aa5a0");
    expect(cols.find((c) => c.properties?.kind === "dest")).toBeTruthy();
  });
});
