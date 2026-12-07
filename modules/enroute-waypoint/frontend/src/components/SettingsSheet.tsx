import type { Preferences } from "../api/types";
import type { GpsStatus, LocationMode } from "../hooks/useLocation";
import { LIKE_OPTIONS } from "../lib/prefs";

type Props = {
  prefs: Preferences;
  onPrefs: (p: Preferences) => void;
  locationMode: LocationMode;
  gpsStatus: GpsStatus;
  accuracyM: number | null;
  onUseGps: () => void;
  onUseSimulated: () => void;
  demoAvailable: boolean;
  onPlayDemo: () => void;
  onClose: () => void;
};

const GPS_TEXT: Record<GpsStatus, string> = {
  off: "Off",
  asking: "Waiting for permission…",
  on: "On",
  denied: "Blocked. Allow location for this site in your browser settings to use it.",
  unavailable: "Not available here. Phones share location only with https pages.",
  error: "Can't get a fix right now. Try near a window or outside.",
};

export function SettingsSheet(p: Props) {
  const set = (patch: Partial<Preferences>) => p.onPrefs({ ...p.prefs, ...patch });
  const mins = Math.round(p.prefs.max_detour_seconds / 60);

  return (
    <div className="scrim" role="dialog" aria-modal="true" aria-labelledby="settings-title" onClick={p.onClose}>
      <div className="dialog settings" onClick={(e) => e.stopPropagation()}>
        <div className="dialog-head">
          <h2 id="settings-title">Preferences</h2>
          <button type="button" className="icon" aria-label="Close" onClick={p.onClose}>
            ✕
          </button>
        </div>

        <section>
          <label htmlFor="detour" className="set-label">
            Longest detour I'll take: <strong>{mins} min</strong>
          </label>
          <input
            id="detour"
            type="range"
            min={1}
            max={15}
            step={1}
            value={mins}
            onChange={(e) => set({ max_detour_seconds: Number(e.target.value) * 60 })}
          />
          <p className="fine">Used when your request doesn't name a time. Detours come from the routing service, never estimated.</p>
        </section>

        <section>
          <label className="toggle">
            <input type="checkbox" checked={p.prefs.hide_known_chains} onChange={(e) => set({ hide_known_chains: e.target.checked })} />
            <span>
              <strong>Hide known chains</strong>
              <br />
              <span className="muted">Waypoint favours independent places. Turn off to see chains too.</span>
            </span>
          </label>
        </section>

        <section>
          <p className="set-label">I usually like</p>
          <div className="chips">
            {LIKE_OPTIONS.map((o) => {
              const on = p.prefs.likes.includes(o);
              return (
                <button
                  key={o}
                  type="button"
                  className={`chip${on ? " on" : ""}`}
                  aria-pressed={on}
                  onClick={() => set({ likes: on ? p.prefs.likes.filter((x) => x !== o) : [...p.prefs.likes, o] })}
                >
                  {o}
                </button>
              );
            })}
          </div>
          <label htmlFor="avoid" className="set-label">
            Avoid
          </label>
          <input
            id="avoid"
            className="text-input"
            value={p.prefs.avoid}
            maxLength={120}
            onChange={(e) => set({ avoid: e.target.value })}
            placeholder="e.g. seafood, loud places"
          />
        </section>

        <section>
          <p className="set-label">Location</p>
          <div className="seg" role="radiogroup" aria-label="Location source">
            <button type="button" role="radio" aria-checked={p.locationMode === "simulated"} className={p.locationMode === "simulated" ? "on" : ""} onClick={p.onUseSimulated}>
              🗽 Simulated NYC walk
            </button>
            <button type="button" role="radio" aria-checked={p.locationMode === "gps"} className={p.locationMode === "gps" ? "on" : ""} onClick={p.onUseGps}>
              📍 My GPS
            </button>
          </div>
          <p className="fine">
            GPS: {GPS_TEXT[p.gpsStatus]}
            {p.gpsStatus === "on" && p.accuracyM !== null ? ` (accurate to about ${Math.round(p.accuracyM)} m)` : ""}. Your location is used
            only while the app is open and is not saved.
          </p>
        </section>

        {p.demoAvailable ? (
          <section>
            <button type="button" className="block" onClick={p.onPlayDemo}>
              ▶ Play the demo walk
            </button>
            <p className="fine">Runs the presentation storyboard with simulated data: plan, ask, approve, photo, suggestion.</p>
          </section>
        ) : null}

        <p className="fine">Preferences are kept on this phone only.</p>
      </div>
    </div>
  );
}
