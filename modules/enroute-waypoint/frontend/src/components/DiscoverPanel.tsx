import type { Recommendation, Route } from "../api/types";
import { DEFAULT_GATE } from "../lib/discoverGate";
import { RecommendationCard } from "./RecommendationCard";

type Props = {
  route: Route | null;
  optedIn: boolean;
  status: string;
  suggestions: Recommendation[];
  walking: boolean;
  simulated: boolean;
  onToggle: (on: boolean) => void;
  onAdd: (rec: Recommendation) => void;
  onWalk: () => void;
  /** false → no Discover endpoint on the backend yet. */
  connected?: boolean;
};

export function DiscoverPanel({ route, optedIn, status, suggestions, walking, simulated, onToggle, onAdd, onWalk, connected = true }: Props) {
  return (
    <div className="discover">
      {!connected ? (
        <p className="gu-notice">
          ℹ Discover isn't connected to the backend yet. Person 3's trigger and suggestion code exists, but no endpoint calls it. The
          app still runs the same walking and cooldown rules.
        </p>
      ) : null}
      <label className="toggle">
        <input type="checkbox" checked={optedIn} onChange={(e) => onToggle(e.target.checked)} disabled={!route} />
        <span>
          <strong>Suggest independent places as I walk</strong>
          <br />
          <span className="muted">
            Off by default. At most one suggestion every {DEFAULT_GATE.cooldownSeconds / 60} minutes, and only after you've
            moved {DEFAULT_GATE.movementMeters} m.
          </span>
        </span>
      </label>
      {!route ? <p className="empty">Set a destination first.</p> : null}
      {optedIn ? <p className="muted status-line">{status}</p> : null}
      {route && optedIn && simulated ? (
        <button type="button" onClick={onWalk} disabled={walking} className="block">
          {walking ? "Walking the route…" : "▶ Simulate walking the route"}
        </button>
      ) : null}
      {suggestions.map((r) => (
        <RecommendationCard key={r.place_id} rec={r} added={route?.stops.some((s) => s.place_id === r.place_id)} onAdd={() => onAdd(r)} />
      ))}
    </div>
  );
}
