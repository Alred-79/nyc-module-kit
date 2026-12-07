import { describe, expect, it } from "vitest";
import { createElement, type ReactElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import fixtures from "../api/fixtures/subway.json";
import type { ElevatorRow, Reply } from "../api/subway";
import { levelsOf, STATION_LAYER, stationModel, statusOf, type StationModel } from "./model";
import { Station2D } from "./Station2D";
import { StationText } from "./StationText";

const kings = stationModel("Kings Hwy", fixtures.elevators_kings_hwy as unknown as Reply<ElevatorRow[]>);
const jay = stationModel("Jay St-MetroTech", fixtures.elevators_jay as unknown as Reply<ElevatorRow[]>);
const unknown = stationModel("Nowhere", fixtures.elevators_unknown as unknown as Reply<ElevatorRow[]>);
const html = (c: (p: { model: StationModel }) => ReactElement | null, model: StationModel) => renderToStaticMarkup(createElement(c, { model }));

describe("station layer", () => {
  it("declares a LayerSpec owned by enroute", () => {
    expect(STATION_LAYER).toMatchObject({ owner_team: "enroute", kind: "pins", source_tool: "station_card" });
    expect(STATION_LAYER.legend.map((l) => l.key)).not.toContain("working");
  });

  it("reads levels from the MTA's serving text", () => {
    expect(levelsOf("Mezzanine to Coney Island-bound platform.")).toEqual({ from: "mezzanine", to: "platform", platformLabel: "Coney Island-bound" });
    expect(levelsOf("Street (SE corner of Kings Highway and McDonald Av) to mezzanine.")).toMatchObject({ from: "street", to: "mezzanine" });
  });

  it("never turns 'not on the outage list' into 'working'", () => {
    for (const m of [kings, jay]) {
      const text = html(StationText, m) + html(Station2D, m);
      expect(text).not.toMatch(/\bworking\b/i);
    }
    expect(kings.elevators.every((e) => e.status === "no_outage_listed")).toBe(true);
  });

  it("shows the MTA words unaltered, with their time", () => {
    const text = html(StationText, kings);
    expect(text).toContain("no outage listed, as of 14:21");
    expect(text).toContain("Unofficial summary of public records");
    expect(text).toContain("as of 14:21");
  });

  it("marks a checked rider report", () => {
    const el708 = jay.elevators.find((e) => e.id === "EL708")!;
    expect(el708.status).toBe("report_verified");
    expect(statusOf({ ...(fixtures.elevators_kings_hwy.answer[0] as unknown as ElevatorRow), mta_rows: [{ reason: "Repair" }] })).toBe("outage_listed");
  });

  it("text version snapshot (Kings Hwy)", () => expect(html(StationText, kings)).toMatchSnapshot());
  it("2D version snapshot (Kings Hwy)", () => expect(html(Station2D, kings)).toMatchSnapshot());
  it("text version snapshot (Jay St, report checked)", () => expect(html(StationText, jay)).toMatchSnapshot());
  it("2D version snapshot (Jay St, report checked)", () => expect(html(Station2D, jay)).toMatchSnapshot());
  it("unknown station shows only the reason", () => {
    expect(html(Station2D, unknown)).toBe("");
    expect(html(StationText, unknown)).toMatchSnapshot();
  });
});
