import type { Recommendation } from "../api/types";
import { formatDetour, inspectionLabel } from "../lib/format";

type Props = {
  rec: Recommendation;
  busy: boolean;
  /** The agent proposed this stop (backend propose_stop); saying no tells the backend. */
  fromAgent?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
};

/** The route changes only after this explicit yes. */
export function ConfirmStop({ rec, busy, fromAgent, onConfirm, onCancel }: Props) {
  return (
    <div className="scrim" role="dialog" aria-modal="true" aria-labelledby="confirm-title">
      <div className="dialog">
        {fromAgent ? <p className="muted small-text">The agent suggests this stop</p> : null}
        <h2 id="confirm-title">Add {rec.name} to your route?</h2>
        <p>
          {formatDetour(rec.detour_seconds)}. Your destination stays the same.
        </p>
        <p className="muted">{inspectionLabel(rec)}</p>
        <div className="dialog-actions">
          <button type="button" onClick={onCancel} disabled={busy}>
            Not now
          </button>
          <button type="button" className="primary" onClick={onConfirm} disabled={busy}>
            {busy ? "Updating route…" : "Yes, add stop"}
          </button>
        </div>
      </div>
    </div>
  );
}
