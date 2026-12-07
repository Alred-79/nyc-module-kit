import { useEffect, useState } from "react";
import type { Route } from "../api/types";
import { formatAsOf, formatDistance, formatDuration } from "../lib/format";
import { API_MODE } from "../api/client";

type Props = {
  route: Route | null;
  loading: boolean;
  /** Set when real GPS is on; otherwise the walker types a start point. */
  gpsLabel: string | null;
  onSubmit: (destination: string, start: string) => void;
  /** Missing when the backend can't remove stops yet; the ✕ is then hidden. */
  onRemoveStop?: (id: string) => void;
  onOpenSettings: () => void;
};

// In live mode, Madison Square Park sits next to the backend's sample places, so Ask finds them.
const SUGGESTED = API_MODE === "live" ? ["Madison Square Park", "Tompkins Square Park"] : ["Tompkins Square Park", "Washington Square Park"];

export function TripBar({ route, loading, gpsLabel, onSubmit, onRemoveStop, onOpenSettings }: Props) {
  const [dest, setDest] = useState("");
  const [start, setStart] = useState("");
  const [editing, setEditing] = useState(!route);
  const showForm = editing || !route;

  // A new route (typed here, or started by the demo) folds the form into the summary.
  useEffect(() => {
    if (route) setEditing(false);
  }, [route?.route_id]); // eslint-disable-line react-hooks/exhaustive-deps

  const submit = (d: string) => {
    if (!d.trim()) return;
    onSubmit(d.trim(), start.trim());
    setEditing(false);
  };

  return (
    <header className="tripbar">
      {showForm ? (
        <form
          className="trip-form"
          onSubmit={(e) => {
            e.preventDefault();
            submit(dest);
          }}
        >
          <div className="field-row">
            <span className="field-dot from" aria-hidden />
            {gpsLabel ? (
              <span className="from-gps">{gpsLabel}</span>
            ) : (
              <>
                <label htmlFor="start" className="sr-only">
                  Starting point
                </label>
                <input
                  id="start"
                  value={start}
                  onChange={(e) => setStart(e.target.value)}
                  placeholder="From: Union Square (or a station)"
                  autoComplete="off"
                />
              </>
            )}
            <button type="button" className="icon" aria-label="Settings and preferences" onClick={onOpenSettings}>
              ⚙
            </button>
          </div>
          <div className="field-row">
            <span className="field-dot to" aria-hidden />
            <label htmlFor="dest" className="sr-only">
              Where to?
            </label>
            <input
              id="dest"
              value={dest}
              onChange={(e) => setDest(e.target.value)}
              placeholder="Where are you walking to?"
              autoComplete="off"
              enterKeyHint="go"
            />
            <button type="submit" className="primary" disabled={loading || !dest.trim()}>
              {loading ? "…" : "Go"}
            </button>
          </div>
          {!route ? (
            <div className="chips">
              {SUGGESTED.map((s) => (
                <button key={s} type="button" className="chip" onClick={() => { setDest(s); submit(s); }}>
                  {s}
                </button>
              ))}
            </div>
          ) : null}
        </form>
      ) : (
        <div className="trip-summary">
          <button type="button" className="trip-edit" onClick={() => setEditing(true)} aria-label="Change trip">
            <span className="trip-to">To {route.destination.label}</span>
            <span className="muted small-text">From {route.origin.label} · change</span>
          </button>
          <button type="button" className="icon" aria-label="Settings and preferences" onClick={onOpenSettings}>
            ⚙
          </button>
        </div>
      )}
      {route ? (
        <>
          <p className="route-summary">
            <strong>{formatDuration(route.duration_s)}</strong> · {formatDistance(route.distance_m)} walk
            <span className="muted source">
              {route.source}, as of {formatAsOf(route.as_of)}
            </span>
          </p>
          {route.stops.length ? (
            <ul className="stops" aria-label="Stops on your route">
              {route.stops.map((s) => (
                <li key={s.place_id} className="stop-chip">
                  <span>📍 {s.name}</span>
                  {onRemoveStop ? (
                    <button type="button" aria-label={`Remove ${s.name}`} onClick={() => onRemoveStop(s.place_id)}>
                      ✕
                    </button>
                  ) : null}
                </li>
              ))}
            </ul>
          ) : null}
        </>
      ) : null}
    </header>
  );
}
