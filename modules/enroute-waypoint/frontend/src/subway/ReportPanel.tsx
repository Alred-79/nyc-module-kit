import { useEffect, useRef, useState } from "react";
import { subwayApi, type IntakeChoice, type IntakeDraft, type ReportResult } from "../api/subway";
import { FaceCheckError, warmUpFaceCheck } from "../lib/faceBlur";
import { preparePhoto } from "../lib/image";
import { useSpeech } from "../hooks/useSpeech";
import { hhmm, stationModel, type StationModel } from "../station/model";
import { StationCard } from "../station/StationCard";

type Step = { kind: "write" } | { kind: "check"; draft: IntakeDraft; reason: string; channel: "text" | "photo" } | { kind: "done"; result: ReportResult };

const RESULT: Record<string, { label: string; tone: string }> = {
  verified: { label: "Confirmed", tone: "ok" },
  contradicted: { label: "Contradicted", tone: "bad" },
  unverifiable: { label: "Not enough to confirm yet", tone: "warn" },
};
const OFFICIAL: Record<string, string> = {
  agrees: "The MTA lists this outage too.",
  disagrees: "The MTA feed doesn't list this outage.",
  silent: "There was no fresh MTA data to compare with.",
};

/** "2026-12-07T23:05" in the phone's own time, for a datetime-local input. */
function localNow(): string {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

/**
 * Report an elevator that is out: type or photograph it, check what was understood, fill in what's
 * missing, then submit. Nothing is sent as a report until the person taps "Submit report".
 */
export function ReportPanel({ sessionId, active }: { sessionId: string; active: boolean }) {
  const [step, setStep] = useState<Step>({ kind: "write" });
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [equipment, setEquipment] = useState<string>("");
  const [choices, setChoices] = useState<IntakeChoice[]>([]);
  const [station, setStation] = useState("");
  const [seenAt, setSeenAt] = useState(localNow);
  const [sure, setSure] = useState(false);
  const [card, setCard] = useState<StationModel | null>(null);
  const [faces, setFaces] = useState<number | null>(null);
  const photoInput = useRef<HTMLInputElement>(null);
  // Load the face detector only once the report screen is actually open.
  useEffect(() => {
    if (active) warmUpFaceCheck();
  }, [active]);
  const speech = useSpeech((heard) => setText((t) => (t ? `${t} ${heard}` : heard)));

  const run = async (job: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await job();
    } catch (e) {
      setError(
        e instanceof FaceCheckError
          ? "Couldn't check this photo for faces, so it wasn't sent. Type what the sign says instead."
          : e instanceof Error
            ? e.message
            : "Something went wrong.",
      );
    } finally {
      setBusy(false);
    }
  };

  const openDraft = (reply: Awaited<ReturnType<typeof subwayApi.intake>>, channel: "text" | "photo") => {
    if (reply.answer === "UNKNOWN") {
      setError(reply.reason);
      return;
    }
    const d = reply.answer;
    const id = d.fields.equipment_id?.value;
    setEquipment(id && id !== "UNKNOWN" ? id : "");
    setChoices(d.choices);
    const st = d.fields.station?.value;
    setStation(st && st !== "UNKNOWN" ? st : "");
    const seen = d.fields.observed_at?.value;
    setSeenAt(seen && seen !== "UNKNOWN" ? seen.slice(0, 16) : localNow());
    setSure(d.fields.status?.value === "out");
    setStep({ kind: "check", draft: d, reason: reply.reason, channel });
  };

  const readText = () => run(async () => openDraft(await subwayApi.intake({ text: text.trim(), kind: "elevator_out" }), "text"));

  const readPhoto = (file: File | undefined) =>
    file &&
    run(async () => {
      const { dataUrl, facesBlurred } = await preparePhoto(file); // faces blurred on the phone first
      setFaces(facesBlurred);
      openDraft(await subwayApi.intake({ photo: dataUrl, kind: "elevator_out" }), "photo");
      if (photoInput.current) photoInput.current.value = "";
    });

  const findElevators = () =>
    run(async () => {
      const reply = await subwayApi.elevators(station.trim());
      if (reply.answer === "UNKNOWN" || !Array.isArray(reply.answer)) {
        setChoices([]);
        setError(reply.reason);
        return;
      }
      setChoices(reply.answer.map((r) => ({ equipment_id: r.equipment_id, station: r.station, serving: r.serving })));
    });

  const submit = (draft: IntakeDraft, channel: "text" | "photo") =>
    run(async () => {
      const result = await subwayApi.report({
        equipment_id: equipment,
        session_id: sessionId,
        observed_at: seenAt,
        channel,
        media_hash: draft.draft.media_hash,
        parse_confidence: draft.draft.parse_confidence,
      });
      setStep({ kind: "done", result });
      const at = choices.find((c) => c.equipment_id === equipment)?.station ?? station;
      if (at) {
        const reply = await subwayApi.elevators(at);
        setCard(stationModel(at, reply));
      }
    });

  const reset = () => {
    setStep({ kind: "write" });
    setText("");
    setCard(null);
    setFaces(null);
    setError(null);
  };

  if (step.kind === "write") {
    return (
      <div className="report">
        <p className="muted">Seen an elevator out of service? Say where, which one if you know, and when.</p>
        <label htmlFor="report-text" className="sr-only">
          Your report
        </label>
        <textarea
          id="report-text"
          className="text-input tall"
          value={text}
          maxLength={4000}
          onChange={(e) => setText(e.target.value)}
          placeholder="e.g. The elevator at Jay St-MetroTech to the Coney Island-bound F is out, saw it at 11:05 pm"
        />
        <div className="row">
          {speech.supported ? (
            <button type="button" className={`icon mic${speech.listening ? " live" : ""}`} aria-label="Speak your report" onClick={speech.listening ? speech.stop : speech.start}>
              🎤
            </button>
          ) : null}
          <button type="button" className="primary grow" disabled={busy || !text.trim()} onClick={readText}>
            {busy ? "Reading…" : "Check my report"}
          </button>
        </div>
        <input ref={photoInput} id="report-photo" type="file" accept="image/*" capture="environment" className="sr-only" onChange={(e) => readPhoto(e.target.files?.[0])} />
        <label htmlFor="report-photo" className={`button block${busy ? " disabled" : ""}`}>
          📷 Photograph the elevator sign instead
        </label>
        <p className="fine">Faces are blurred and location data removed on your phone before a photo is sent. It is read once and not stored. Nothing is reported until you check it and tap Submit.</p>
        {error ? <p className="bubble error" role="alert">{error}</p> : null}
      </div>
    );
  }

  if (step.kind === "check") {
    const f = step.draft.fields;
    const quote = (k: string) => (f[k]?.quote ? <span className="quote">from “{f[k].quote}”</span> : <span className="quote missing">not in your report</span>);
    const canSubmit = !!equipment && !!seenAt && sure && !busy;
    return (
      <div className="report">
        <h3>Check your report</h3>
        {faces ? <p className="fine">{faces === 1 ? "1 face was" : `${faces} faces were`} blurred before sending.</p> : null}
        <dl className="draft">
          <dt>Station</dt>
          <dd>
            {f.station?.value !== "UNKNOWN" ? f.station?.value : "—"} {quote("station")}
          </dd>
          <dt>Problem</dt>
          <dd>
            {f.status?.value === "out" ? "Out of service" : "Not clear"} {quote("status")}
          </dd>
          <dt>Seen</dt>
          <dd>
            <input type="datetime-local" className="text-input" value={seenAt} onChange={(e) => setSeenAt(e.target.value)} aria-label="When you saw it" /> {quote("observed_at")}
          </dd>
          <dt>Elevator</dt>
          <dd>
            {equipment ? <strong>{equipment}</strong> : "Pick one below"} {quote("equipment_id")}
          </dd>
        </dl>

        {!equipment || choices.length ? (
          <fieldset className="choices">
            <legend>Which elevator?</legend>
            {!choices.length ? (
              <div className="row">
                <input className="text-input grow" value={station} onChange={(e) => setStation(e.target.value)} placeholder="Station name, e.g. Kings Hwy" aria-label="Station name" />
                <button type="button" disabled={busy || !station.trim()} onClick={findElevators}>
                  Find
                </button>
              </div>
            ) : null}
            {choices.map((c) => (
              <label key={c.equipment_id} className="choice">
                <input type="radio" name="elevator" checked={equipment === c.equipment_id} onChange={() => setEquipment(c.equipment_id)} />
                <span>
                  <strong>{c.equipment_id}</strong> · {c.station}
                  <br />
                  <span className="muted">{c.serving}</span>
                </span>
              </label>
            ))}
          </fieldset>
        ) : null}

        <label className="toggle">
          <input type="checkbox" checked={sure} onChange={(e) => setSure(e.target.checked)} />
          <span>I saw this elevator out of service.</span>
        </label>
        <p className="fine">{step.reason}</p>
        {error ? <p className="bubble error" role="alert">{error}</p> : null}
        <div className="dialog-actions">
          <button type="button" onClick={reset} disabled={busy}>
            Start over
          </button>
          <button type="button" className="primary" disabled={!canSubmit} onClick={() => submit(step.draft, step.channel)}>
            {busy ? "Checking…" : "Submit report"}
          </button>
        </div>
      </div>
    );
  }

  const { report, verification: v, sandbox } = step.result;
  const r = RESULT[v.result] ?? { label: v.result, tone: "warn" };
  return (
    <div className="report">
      <h3>Report on {report.subject_key.value}</h3>
      <p className={`result-badge ${r.tone}`}>{r.label}</p>
      <p>{v.explanation}</p>
      <p className="muted">{OFFICIAL[v.official_status] ?? `Official status: ${v.official_status}.`}</p>
      <h4>Sources</h4>
      <ul className="sources-list">
        {v.sources.map((s) => (
          <li key={s.dataset_id + (s.row_ref ?? "")}>
            {s.name} <span className="muted">· as of {hhmm(s.as_of)}</span>
          </li>
        ))}
      </ul>
      {v.score ? (
        <p className="fine">
          How this check scores on {v.score.n_cases} replayed cases: {Math.round(v.score.replay_precision * 100)}% precision, {Math.round(v.score.replay_recall * 100)}% recall.
        </p>
      ) : null}
      <p className="fine">{sandbox.note}</p>
      <p className="fine">Your report counts until {hhmm(report.expires_at)}.</p>
      {card ? <StationCard model={card} /> : null}
      <button type="button" className="block" onClick={reset}>
        Report another
      </button>
    </div>
  );
}
