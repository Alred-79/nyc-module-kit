import { useState } from "react";
import { subwayApi, SUBWAY_MODE } from "../api/subway";
import { stationModel, type StationModel } from "../station/model";
import { StationCard } from "../station/StationCard";
import { ReportPanel } from "./ReportPanel";
import { TripPanel } from "./TripPanel";

type View = "report" | "trip" | "station";

function StationLookup() {
  const [name, setName] = useState(SUBWAY_MODE === "mock" ? "Kings Hwy" : "");
  const [model, setModel] = useState<StationModel | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const look = async () => {
    setBusy(true);
    setError(null);
    try {
      setModel(stationModel(name.trim(), await subwayApi.elevators(name.trim())));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't load that station.");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="station-lookup">
      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault();
          void look();
        }}
      >
        <input className="text-input grow" value={name} onChange={(e) => setName(e.target.value)} placeholder="Station, e.g. Kings Hwy" aria-label="Station name" />
        <button type="submit" className="primary" disabled={busy || !name.trim()}>
          {busy ? "…" : "Show"}
        </button>
      </form>
      {error ? <p className="bubble error" role="alert">{error}</p> : null}
      {model ? <StationCard model={model} /> : <p className="muted">See each elevator, what the MTA lists and checked rider reports.</p>}
    </div>
  );
}

export function SubwayPanel({ sessionId, active }: { sessionId: string; active: boolean }) {
  const [view, setView] = useState<View>("report");
  return (
    <div className="subway">
      <div className="seg" role="tablist" aria-label="Subway">
        {(
          [
            ["report", "Report elevator"],
            ["trip", "Step-free trip"],
            ["station", "Station"],
          ] as [View, string][]
        ).map(([v, label]) => (
          <button key={v} type="button" role="tab" aria-selected={view === v} className={view === v ? "on" : ""} onClick={() => setView(v)}>
            {label}
          </button>
        ))}
      </div>
      {SUBWAY_MODE === "mock" ? <p className="fine">Replayed MTA data saved Dec 7, 14:21. Riders are made up.</p> : null}
      {/* Keep each view mounted so a half-written report or a saved trip survives switching. */}
      <div hidden={view !== "report"}>
        <ReportPanel sessionId={sessionId} active={active && view === "report"} />
      </div>
      <div hidden={view !== "trip"}>
        <TripPanel sessionId={sessionId} />
      </div>
      <div hidden={view !== "station"}>
        <StationLookup />
      </div>
    </div>
  );
}
