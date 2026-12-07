import { hhmm, legendFor, type StationModel } from "./model";

/** Text version of the station layer: works with no graphics at all, and is what screen readers get. */
export function StationText({ model }: { model: StationModel }) {
  if (model.unknown) {
    return (
      <section className="station-text" aria-label={`Elevators at ${model.station}`}>
        <h3>{model.station}</h3>
        <p>{model.reason}</p>
        <p className="fine">Unofficial summary of public records · as of {hhmm(model.asOf)}</p>
      </section>
    );
  }
  return (
    <section className="station-text" aria-label={`Elevators at ${model.station}`}>
      <h3>{model.station}</h3>
      <ul>
        {model.elevators.map((e) => (
          <li key={e.id}>
            <p>
              <strong>{e.id}</strong> · {e.lines} · {legendFor(e.status).label}
            </p>
            <p className="muted">{e.serving}</p>
            <p>
              MTA: <q>{e.mta}</q>
            </p>
            {e.mtaRows.map((r, i) => (
              <p key={i} className="fine">
                MTA row: {r.reason ?? "—"}, out since {r.outagedate ?? "—"}, estimated return {r.estimatedreturntoservice ?? "—"}
              </p>
            ))}
            {e.upcoming.map((r, i) => (
              <p key={`u${i}`} className="fine">
                MTA planned: {r.reason ?? "—"} from {r.outagedate ?? "—"} to {r.estimatedreturntoservice ?? "—"}
              </p>
            ))}
            {e.reports.length ? (
              <p className="fine">Rider reports: {e.reports.map((r) => `${r.label} (${r.state})`).join("; ")}</p>
            ) : null}
          </li>
        ))}
      </ul>
      <p className="fine">{model.reason}</p>
      <p className="fine">Unofficial summary of public records · MTA data as of {hhmm(model.asOf)}</p>
    </section>
  );
}
