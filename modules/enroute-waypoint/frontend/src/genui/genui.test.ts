import { describe, expect, it } from "vitest";
import { validateUi, LIMITS } from "./schema";
import { isVague, planUi } from "./planner";
import type { Recommendation } from "../api/types";

const rec = (id: string, extra: Partial<Recommendation> = {}): Recommendation => ({
  place_id: id, name: id, category: "Cafe", location: { lat: 40.73, lng: -73.98 }, rating: 4.5, detour_seconds: 120,
  inspection_grade: "A", inspection_date: "2026-10-01", is_known_chain: false, municipal_data_available: true,
  why: "", sources: [], ...extra,
});
const ids = ["a", "b", "c"];

describe("validateUi keeps the agent to layout, never facts", () => {
  it("drops unknown block types and non-arrays", () => {
    expect(validateUi("<script>", ids)).toEqual([]);
    expect(validateUi([{ type: "html", html: "<img onerror=x>" }, { type: "iframe" }], ids)).toEqual([]);
  });
  it("drops place ids the tools didn't return", () => {
    const out = validateUi([{ type: "place_cards", ids: ["a", "invented", "a", "b"], layout: "carousel" }], ids);
    expect(out).toEqual([{ type: "place_cards", ids: ["a", "b"], layout: "carousel" }]);
    expect(validateUi([{ type: "place_cards", ids: ["invented"] }], ids)).toEqual([]);
  });
  it("won't let an action add a stop the tools didn't find", () => {
    const out = validateUi([{ type: "actions", buttons: [{ label: "Go", action: { type: "add_stop", place_id: "nope" } }, { label: "OK", action: { type: "add_stop", place_id: "a" } }] }], ids);
    expect(out).toEqual([{ type: "actions", buttons: [{ label: "OK", action: { type: "add_stop", place_id: "a" } }] }]);
  });
  it("strips control characters and caps text", () => {
    const [b] = validateUi([{ type: "text", text: "hi\u0000\n there " + "x".repeat(500) }], ids);
    expect(b.type === "text" && b.text.startsWith("hi there")).toBe(true);
    expect(b.type === "text" && b.text.length).toBe(LIMITS.text);
  });
  it("needs two places to compare and only known rows", () => {
    expect(validateUi([{ type: "compare_table", ids: ["a"], rows: ["detour"] }], ids)).toEqual([]);
    const [t] = validateUi([{ type: "compare_table", ids: ["a", "b"], rows: ["detour", "price", "grade"], highlight: "zzz" }], ids);
    expect(t).toEqual({ type: "compare_table", ids: ["a", "b"], rows: ["detour", "grade"], highlight: null });
  });
  it("caps the number of blocks", () => {
    const many = Array.from({ length: 20 }, () => ({ type: "text", text: "x" }));
    expect(validateUi(many, ids)).toHaveLength(LIMITS.blocks);
  });
});

describe("mock planner picks a layout from the request", () => {
  const recs = [rec("a", { detour_seconds: 200 }), rec("b", { detour_seconds: 60, rating: 4.9 }), rec("c", { municipal_data_available: false })];
  const types = (m: string) => planUi(m, recs, 300).map((b) => b.type);
  it("asks back when the request is vague", () => {
    expect(isVague("I'm hungry")).toBe(true);
    expect(isVague("Thai near Avenue A")).toBe(false);
  });
  it("compares when asked which is best or cleanest", () => {
    expect(types("which coffee place is best")).toContain("compare_table");
    expect(types("cleanest thai")).toContain("compare_table");
  });
  it("shows a time budget when in a hurry", () => {
    expect(types("coffee, I'm in a hurry")).toContain("detour_budget");
  });
  it("warns when a place has no inspection record", () => {
    expect(types("coffee")).toContain("notice");
  });
  it("shows the single place instead of an empty comparison", () => {
    const one = planUi("which is best", [recs[0]], 300);
    expect(one.map((b) => b.type)).toContain("place_cards");
    expect(one.map((b) => b.type)).not.toContain("compare_table");
  });
  it("everything it plans survives validation", () => {
    for (const m of ["coffee", "which is best", "in a hurry", "cleanest"]) {
      const plan = planUi(m, recs, 300);
      expect(validateUi(plan, recs.map((r) => r.place_id))).toEqual(plan);
    }
  });
});
