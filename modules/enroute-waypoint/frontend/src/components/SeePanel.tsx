import { useEffect, useRef, useState } from "react";
import type { LatLng, Route, SeeResponse } from "../api/types";
import { api } from "../api/client";
import { preparePhoto } from "../lib/image";
import { FaceCheckError, warmUpFaceCheck } from "../lib/faceBlur";
import { formatDistance, maneuverRotation } from "../lib/format";

type Props = {
  route: Route | null;
  stepIndex: number;
  position: LatLng | null;
  /** Increments when the demo walk wants a sample photo taken. */
  demoPhotoKey?: number;
  /** false → the backend has no photo endpoint yet; the app says so instead of faking an answer. */
  connected?: boolean;
};

/** A drawn stand-in for a street photo, used only by the demo walk. */
async function samplePhoto(): Promise<File> {
  const c = document.createElement("canvas");
  c.width = 1200;
  c.height = 900;
  const g = c.getContext("2d")!;
  const sky = g.createLinearGradient(0, 0, 0, 520);
  sky.addColorStop(0, "#9fb7cc");
  sky.addColorStop(1, "#d9e2e8");
  g.fillStyle = sky;
  g.fillRect(0, 0, 1200, 900);
  g.fillStyle = "#7d6a5a";
  g.fillRect(0, 180, 380, 420);
  g.fillStyle = "#a08a74";
  g.fillRect(820, 140, 380, 460);
  g.fillStyle = "#5b5f63";
  g.fillRect(0, 600, 1200, 300);
  g.fillStyle = "#f2f2f2";
  for (let x = 380; x < 820; x += 70) g.fillRect(x, 700, 40, 160);
  g.fillStyle = "#1f6b45";
  g.fillRect(470, 230, 260, 70);
  g.fillStyle = "#ffffff";
  g.font = "bold 44px system-ui, sans-serif";
  g.fillText("E 14 St", 520, 280);
  g.fillStyle = "rgba(0,0,0,.55)";
  g.fillRect(20, 20, 300, 50);
  g.fillStyle = "#fff";
  g.font = "26px system-ui, sans-serif";
  g.fillText("Sample photo (demo)", 36, 54);
  const blob = await new Promise<Blob>((res) => c.toBlob((b) => res(b!), "image/jpeg", 0.85));
  return new File([blob], "demo.jpg", { type: "image/jpeg" });
}

/**
 * See: one photo → help tied to the next verified route step.
 * The arrow comes only from the route step, never from the photo or the model.
 */
export function SeePanel({ route, stepIndex, position, demoPhotoKey = 0, connected = true }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [answer, setAnswer] = useState<SeeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [faces, setFaces] = useState<number | null>(null);
  useEffect(() => warmUpFaceCheck(), []);
  const answerRef = useRef<HTMLDivElement>(null);

  // Bring the answer into view on small screens, where the photo pushes it down.
  useEffect(() => {
    if (answer) answerRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [answer]);

  useEffect(() => {
    if (demoPhotoKey > 0) void samplePhoto().then((f) => onPhoto(f));
  }, [demoPhotoKey]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!route) return <p className="empty">Set a destination first. See explains your next step from a photo.</p>;
  const step = route.steps[stepIndex] ?? route.steps[0];

  async function onPhoto(file: File | undefined) {
    if (!file || !route) return;
    setError(null);
    setAnswer(null);
    setFaces(null);
    setBusy(true);
    try {
      // Faces are pixelated here, on the phone. If that check can't run, the photo is not sent.
      const { dataUrl, facesBlurred } = await preparePhoto(file);
      setPreview(dataUrl);
      setFaces(facesBlurred);
      setAnswer(await api.see({ route_id: route.route_id, step_index: stepIndex, photo: dataUrl, location: position, heading: null }));
    } catch (e) {
      setError(
        e instanceof FaceCheckError
          ? "Couldn't check this photo for faces, so it wasn't sent. Try again, or follow the map."
          : e instanceof Error
            ? e.message
            : "Couldn't read that photo.",
      );
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  }

  const fellBack = answer && !answer.matches_route;

  return (
    <div className="see">
      <div className="next-step">
        <div className="arrow" style={{ transform: `rotate(${maneuverRotation(step.maneuver)}deg)` }} aria-hidden>
          ↑
        </div>
        <div>
          <p className="muted">Next step (from your route)</p>
          <p className="step-text">{step.instruction}</p>
          {step.distance_m > 0 ? <p className="muted">then {formatDistance(step.distance_m)}</p> : null}
        </div>
      </div>

      {!connected ? (
        <p className="gu-notice">ℹ Photo help isn't available here. The step and arrow above come from your route.</p>
      ) : null}
      <input
        ref={input}
        disabled={!connected}
        type="file"
        accept="image/*"
        capture="environment"
        className="sr-only"
        id="see-photo"
        onChange={(e) => onPhoto(e.target.files?.[0])}
      />
      <label htmlFor="see-photo" className={`button primary block${busy || !connected ? " disabled" : ""}`}>
        {busy ? "Reading your photo…" : "📷 Take a photo of where you are"}
      </label>
      <p className="fine">
        Before anything is sent, your phone shrinks the photo, blurs any faces and removes its hidden location data. It is used
        once and not stored.
      </p>

      {preview ? <img src={preview} alt="Your photo, as sent" className="see-preview" /> : null}
      {faces ? <p className="fine">{faces === 1 ? "1 face was" : `${faces} faces were`} blurred before sending.</p> : null}
      {error ? <p className="bubble error" role="alert">{error}</p> : null}

      {answer && !fellBack ? (
        <div className="see-answer">
          <p>{answer.guidance}</p>
          {answer.description ? <p>{answer.description}</p> : null}
          {answer.evidence.length ? (
            <p className="muted">Seen in your photo: {answer.evidence.join(", ")}</p>
          ) : null}
        </div>
      ) : null}
      {fellBack ? (
        <div className="see-answer warn" role="status">
          <p>I can't match this photo to your route with confidence. Follow the map and the step above.</p>
          {answer?.description ? <p className="muted">{answer.description} That doesn't confirm your step.</p> : null}
        </div>
      ) : null}
      <div ref={answerRef} />
      <p className="fine">Waypoint never tells you whether it is safe to cross. Check traffic yourself.</p>
    </div>
  );
}
