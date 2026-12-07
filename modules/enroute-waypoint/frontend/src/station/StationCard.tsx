import { useState } from "react";
import type { StationModel } from "./model";
import { Station2D } from "./Station2D";
import { StationText } from "./StationText";

/**
 * The station layer as the app shows it today: 2D and text. The 3D version plugs into the
 * owner's card shell (infra/cards/shell/) once it exists, using STATION_LAYER and the same model.
 */
export function StationCard({ model }: { model: StationModel }) {
  const [view, setView] = useState<"2d" | "text">(model.unknown ? "text" : "2d");
  return (
    <div className="station-card">
      {!model.unknown ? (
        <div className="seg small" role="tablist" aria-label="Station view">
          <button type="button" role="tab" aria-selected={view === "2d"} className={view === "2d" ? "on" : ""} onClick={() => setView("2d")}>
            2D
          </button>
          <button type="button" role="tab" aria-selected={view === "text"} className={view === "text" ? "on" : ""} onClick={() => setView("text")}>
            Text
          </button>
        </div>
      ) : null}
      {view === "2d" && !model.unknown ? (
        <>
          <h3 className="station-title">{model.station}</h3>
          <Station2D model={model} />
        </>
      ) : (
        <StationText model={model} />
      )}
    </div>
  );
}
