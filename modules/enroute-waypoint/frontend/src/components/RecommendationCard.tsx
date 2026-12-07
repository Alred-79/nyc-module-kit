import type { Recommendation } from "../api/types";
import { formatDetour, inspectionLabel } from "../lib/format";

type Props = {
  rec: Recommendation;
  focused?: boolean;
  added?: boolean;
  onFocus?: () => void;
  onAdd: () => void;
};

export function RecommendationCard({ rec, focused, added, onFocus, onAdd }: Props) {
  const grade = rec.municipal_data_available ? rec.inspection_grade : null;
  return (
    <article className={`rec-card${focused ? " focused" : ""}`} onClick={onFocus}>
      <div className="rec-head">
        <div>
          <h3>{rec.name}</h3>
          <p className="muted">
            {rec.category}
            {rec.rating !== null ? ` · ★ ${rec.rating.toFixed(1)}` : " · no rating"}
            {rec.is_known_chain ? " · known chain" : ""}
          </p>
        </div>
        {grade ? (
          <span className={`grade grade-${grade.toLowerCase()}`} aria-label={`Inspection grade ${grade}`}>
            {grade}
          </span>
        ) : null}
      </div>
      <p className="detour">{formatDetour(rec.detour_seconds)}</p>
      <p className={rec.municipal_data_available ? "inspection" : "inspection unknown"}>{inspectionLabel(rec)}</p>
      {rec.why ? <p className="why">{rec.why}</p> : null}
      <div className="rec-foot">
        <span className="sources">
          Sources: {rec.sources.map((s) => s.name + (s.as_of ? ` (${s.as_of.slice(0, 10)})` : "")).join("; ")}
        </span>
        <button
          type="button"
          className="primary small"
          disabled={added}
          onClick={(e) => {
            e.stopPropagation();
            onAdd();
          }}
        >
          {added ? "Added" : "Add stop"}
        </button>
      </div>
    </article>
  );
}
