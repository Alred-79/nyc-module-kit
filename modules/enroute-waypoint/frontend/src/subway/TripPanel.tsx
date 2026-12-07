import { useCallback, useEffect, useState } from "react";
import { subwayApi, mockSubway, SUBWAY_MODE, type TransitLeg, type TransitTrip } from "../api/subway";
import { hhmm } from "../station/model";

// Official MTA line colours (public), for the route bullets.
const LINE_COLORS: Record<string, string> = {
  A: "#0039A6", C: "#0039A6", E: "#0039A6", B: "#FF6319", D: "#FF6319", F: "#FF6319", M: "#FF6319",
  G: "#6CBE45", J: "#996633", Z: "#996633", L: "#A7A9AC", N: "#FCCC0A", Q: "#FCCC0A", R: "#FCCC0A", W: "#FCCC0A",
  "1": "#EE352E", "2": "#EE352E", "3": "#EE352E", "4": "#00933C", "5": "#00933C", "6": "#00933C", "7": "#B933AD", S: "#808183",
};
const DARK_TEXT = new Set(["N", "Q", "R", "W", "L"]);
const STATE: Record<string, string> = { on_track: "On track", at_risk: "At risk", replanned: "Re-planned", changed: "Changed" };
const REFRESH_MS = 60_000;

function Bullet({ route }: { route: string }) {
  return (
    <span className="bullet" style={{ background: LINE_COLORS[route] ?? "#555", color: DARK_TEXT.has(route) ? "#111" : "#fff" }} aria-label={`${route} train`}>
      {route}
    </span>
  );
}

function Legs({ legs }: { legs: TransitLeg[] }) {
  return (
    <ol className="legs">
      {legs.map((l, i) => (
        <li key={i}>
          <Bullet route={l.route} /> {hhmm(l.depart)} {l.from} → {l.to} <span className="muted">arr. {hhmm(l.arrive)}</span>
        </li>
      ))}
    </ol>
  );
}

/** Default "arrive by": the next half hour, two hours from now, in the phone's time. */
function defaultArriveBy(): string {
  const d = new Date(Date.now() + 2 * 3600_000);
  d.setMinutes(d.getMinutes() < 30 ? 30 : 60, 0, 0);
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

/**
 * Save a subway trip, keep it checked, and offer a new plan when something on the route breaks.
 * The trip changes only when the person taps Accept.
 */
export function TripPanel({ sessionId }: { sessionId: string }) {
  const demo = SUBWAY_MODE === "mock";
  const [from, setFrom] = useState(demo ? "Jay St-MetroTech" : "");
  const [to, setTo] = useState(demo ? "Kings Hwy (F)" : "");
  const [arriveBy, setArriveBy] = useState(demo ? "2026-12-08T00:30" : defaultArriveBy());
  const [stepFree, setStepFree] = useState(true);
  const [trip, setTrip] = useState<TransitTrip | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [checkedAt, setCheckedAt] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (job: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await job();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  const save = () =>
    run(async () => {
      const reply = await subwayApi.saveTrip({ origin: from.trim(), destination: to.trim(), arrive_by: arriveBy, step_free: stepFree, session_id: sessionId });
      if (reply.answer === "UNKNOWN") {
        setTrip(null);
        setError(reply.reason);
        return;
      }
      setTrip(reply.answer);
      setNote(reply.reason);
      setCheckedAt(reply.as_of);
    });

  const refresh = useCallback(async () => {
    if (!trip) return;
    try {
      const t = await subwayApi.getTrip(trip.trip_id);
      setTrip(t);
      setCheckedAt(new Date().toISOString());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't refresh the trip.");
    }
  }, [trip?.trip_id]); // eslint-disable-line react-hooks/exhaustive-deps

  // Re-check every minute while the trip is on screen.
  useEffect(() => {
    if (!trip) return;
    const id = window.setInterval(() => void refresh(), REFRESH_MS);
    return () => window.clearInterval(id);
  }, [trip?.trip_id, refresh]); // eslint-disable-line react-hooks/exhaustive-deps

  const decide = (accept: boolean) =>
    trip?.replan &&
    run(async () => {
      setTrip(await subwayApi.decide(trip.trip_id, trip.replan!.proposal_id, accept));
    });

  if (!trip) {
    return (
      <div className="trip-form-subway">
        <p className="muted">Save a subway trip and Waypoint keeps checking it against elevator outages and checked rider reports.</p>
        <label className="set-label" htmlFor="tf">From station</label>
        <input id="tf" className="text-input" value={from} onChange={(e) => setFrom(e.target.value)} placeholder="e.g. Jay St-MetroTech" />
        <label className="set-label" htmlFor="tt">To station</label>
        <input id="tt" className="text-input" value={to} onChange={(e) => setTo(e.target.value)} placeholder="e.g. Kings Hwy (F)" />
        <label className="set-label" htmlFor="ta">Arrive by</label>
        <input id="ta" className="text-input" type="datetime-local" value={arriveBy} onChange={(e) => setArriveBy(e.target.value)} />
        <label className="toggle">
          <input type="checkbox" checked={stepFree} onChange={(e) => setStepFree(e.target.checked)} />
          <span>
            <strong>Step-free</strong>
            <br />
            <span className="muted">Only stations the MTA lists as accessible, avoiding elevators that are out.</span>
          </span>
        </label>
        {error ? <p className="bubble error" role="alert">{error}</p> : null}
        <button type="button" className="primary block" disabled={busy || !from.trim() || !to.trim() || !arriveBy} onClick={save}>
          {busy ? "Planning…" : "Save trip"}
        </button>
      </div>
    );
  }

  const rp = trip.replan;
  return (
    <div className="trip-view">
      <div className="trip-head">
        <h3>
          {trip.origin} → {trip.destination}
        </h3>
        <span className={`state-badge ${trip.state}`}>{STATE[trip.state] ?? trip.state.replace(/_/g, " ")}</span>
      </div>
      <p className="leave">
        Leave by <strong>{hhmm(trip.start)}</strong> · arrive {hhmm(trip.end)} <span className="muted">(by {hhmm(trip.arrive_by)})</span>
      </p>
      <p className="muted small-text">{trip.label}{trip.replayed_data ? " · replayed MTA data" : ""} · plan version {trip.version}</p>
      <Legs legs={trip.legs} />

      {trip.checks.map((c, i) => (
        <p key={i} className={`gu-notice ${c.status === "block" ? "warn" : ""}`}>
          {c.status === "block" ? "⚠ " : "ℹ "}
          {c.note ?? c.source_id} <span className="muted">· as of {hhmm(c.as_of)}</span>
        </p>
      ))}

      {rp ? (
        <section className="replan" aria-labelledby="replan-title">
          <h4 id="replan-title">{rp.found ? "A new plan is ready" : "No other plan found"}</h4>
          <p className="muted">{rp.why}</p>
          {rp.found && rp.start ? (
            <>
              <div className="compare-times">
                <div>
                  <span className="muted">Now</span>
                  <strong>leave {hhmm(trip.start)}</strong>
                </div>
                <span aria-hidden>→</span>
                <div>
                  <span className="muted">New plan</span>
                  <strong>leave {hhmm(rp.start)}</strong>
                </div>
              </div>
              <p className="small-text">
                Arrive {hhmm(rp.end)} · {rp.label}
              </p>
              <Legs legs={rp.legs} />
              {rp.note ? <p className="fine">{rp.note}</p> : null}
              <p className="fine">Your trip stays as it is until you choose.</p>
              <div className="dialog-actions">
                <button type="button" disabled={busy} onClick={() => decide(false)}>
                  Refuse
                </button>
                <button type="button" className="primary" disabled={busy} onClick={() => decide(true)}>
                  Accept new plan
                </button>
              </div>
            </>
          ) : (
            <div className="dialog-actions">
              <button type="button" disabled={busy} onClick={() => decide(false)}>
                OK
              </button>
            </div>
          )}
        </section>
      ) : null}

      {note ? <p className="fine">{note}</p> : null}
      <p className="fine">Checked {checkedAt ? `at ${new Date(checkedAt).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: false })}` : ""} · re-checks every minute.</p>
      {error ? <p className="bubble error" role="alert">{error}</p> : null}
      <div className="row">
        <button type="button" className="grow" disabled={busy} onClick={() => void refresh()}>
          ↻ Check now
        </button>
        <button type="button" className="grow" disabled={busy} onClick={() => { setTrip(null); setNote(null); }}>
          New trip
        </button>
      </div>
      {demo ? (
        <button
          type="button"
          className="block demo-btn"
          disabled={busy}
          onClick={() =>
            run(async () => {
              await mockSubway.report({ equipment_id: "EL708", session_id: "demo-rider-1", channel: "text" });
              await mockSubway.report({ equipment_id: "EL708", session_id: "demo-rider-2", channel: "text" });
              await refresh();
            })
          }
        >
          Demo: two riders report EL708 at Jay St out
        </button>
      ) : null}
    </div>
  );
}
