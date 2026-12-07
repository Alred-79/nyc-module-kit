import { useEffect } from "react";
import type { Recommendation, Route } from "../api/types";
import { RecommendationCard } from "../components/RecommendationCard";
import { formatDate, formatDetour, formatDuration } from "../lib/format";
import type { Row, UiAction, UiBlock } from "./schema";

type Props = {
  blocks: UiBlock[];
  /** "agent" when the backend sent the layout, "app" when the app picked it from the results. */
  source: "agent" | "app";
  recs: Recommendation[];
  route: Route;
  focusedId: string | null;
  /** Only the newest answer may move the map, so scrolling back through old answers doesn't. */
  latest: boolean;
  onFocus: (id: string) => void;
  onHighlight: (ids: string[]) => void;
  onAdd: (rec: Recommendation) => void;
  onAsk: (text: string) => void;
  onOpenTab: (tab: "see" | "discover") => void;
};

const ROW_LABEL: Record<Row, string> = {
  detour: "Extra walk",
  rating: "Rating",
  grade: "Inspection",
  inspected: "Inspected",
  independent: "Independent",
};

function cell(rec: Recommendation, row: Row): string {
  switch (row) {
    case "detour":
      if (rec.detour_seconds === null) return "unknown";
      return rec.detour_seconds <= 30 ? "none" : `+${formatDuration(rec.detour_seconds)}`;
    case "rating":
      return rec.rating === null ? "—" : `★ ${rec.rating.toFixed(1)}`;
    case "grade":
      return rec.municipal_data_available ? rec.inspection_grade ?? "Not graded" : "No record";
    case "inspected":
      return rec.municipal_data_available && rec.inspection_date ? formatDate(rec.inspection_date) : "—";
    case "independent":
      return rec.is_known_chain ? "Chain" : "Yes";
  }
}

/** Draws the agent's chosen layout. Every fact comes from `recs`, looked up by id. */
export function GenUiRenderer({ blocks, source, recs, route, focusedId, latest, onFocus, onHighlight, onAdd, onAsk, onOpenTab }: Props) {
  const byId = new Map(recs.map((r) => [r.place_id, r]));
  const pick = (ids: string[]) => ids.map((id) => byId.get(id)).filter((r): r is Recommendation => !!r);
  const added = (id: string) => route.stops.some((s) => s.place_id === id);

  const mapIds = blocks.flatMap((b) => (b.type === "map_focus" ? b.ids : []));
  useEffect(() => {
    if (latest && mapIds.length) onHighlight(mapIds);
  }, [latest, mapIds.join(",")]); // eslint-disable-line react-hooks/exhaustive-deps

  const run = (a: UiAction) => {
    if (a.type === "ask") onAsk(a.text);
    else if (a.type === "open_tab") onOpenTab(a.tab);
    else {
      const rec = byId.get(a.place_id);
      if (rec) onAdd(rec); // still opens "Add to your route?"; the agent can't skip it
    }
  };

  return (
    <div className="genui" data-source={source}>
      {blocks.map((b, i) => {
        switch (b.type) {
          case "text":
            return (
              <p key={i} className="bubble agent">
                {b.text}
              </p>
            );
          case "notice":
            return (
              <p key={i} className={`gu-notice ${b.tone}`} role={b.tone === "warn" ? "alert" : "note"}>
                {b.tone === "warn" ? "⚠ " : "ℹ "}
                {b.text}
              </p>
            );
          case "place_cards":
            return (
              <div key={i} className={b.layout === "carousel" ? "gu-carousel" : "gu-list"}>
                {pick(b.ids).map((r) => (
                  <RecommendationCard key={r.place_id} rec={r} focused={r.place_id === focusedId} added={added(r.place_id)} onFocus={() => onFocus(r.place_id)} onAdd={() => onAdd(r)} />
                ))}
              </div>
            );
          case "compare_table": {
            const rs = pick(b.ids);
            return (
              <div key={i} className="gu-compare">
                <table>
                  <thead>
                    <tr>
                      <th scope="col">
                        <span className="sr-only">Detail</span>
                      </th>
                      {rs.map((r) => (
                        <th key={r.place_id} scope="col" className={r.place_id === b.highlight ? "hi" : ""}>
                          <button type="button" className="gu-th" onClick={() => onFocus(r.place_id)}>
                            {r.name}
                          </button>
                          {r.place_id === b.highlight ? <span className="gu-pick">Best fit</span> : null}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {b.rows.map((row) => (
                      <tr key={row}>
                        <th scope="row">{ROW_LABEL[row]}</th>
                        {rs.map((r) => (
                          <td key={r.place_id} className={r.place_id === b.highlight ? "hi" : ""}>
                            {cell(r, row)}
                          </td>
                        ))}
                      </tr>
                    ))}
                    <tr>
                      <th scope="row">
                        <span className="sr-only">Add</span>
                      </th>
                      {rs.map((r) => (
                        <td key={r.place_id} className={r.place_id === b.highlight ? "hi" : ""}>
                          <button type="button" className="primary small" disabled={added(r.place_id)} onClick={() => onAdd(r)}>
                            {added(r.place_id) ? "Added" : "Add"}
                          </button>
                        </td>
                      ))}
                    </tr>
                  </tbody>
                </table>
              </div>
            );
          }
          case "detour_budget":
            return (
              <div key={i} className="gu-budget">
                <p className="gu-cap">Extra walking against your {formatDuration(b.limit_seconds)} limit</p>
                {pick(b.ids).map((r) => {
                  // An unknown detour gets an empty bar and says so, rather than a guessed length.
                  const pct = r.detour_seconds === null ? 0 : Math.min(100, Math.round((r.detour_seconds / b.limit_seconds) * 100));
                  return (
                    <button key={r.place_id} type="button" className="gu-bar-row" onClick={() => onFocus(r.place_id)}>
                      <span className="gu-bar-name">{r.name}</span>
                      <span className="gu-bar-track" aria-hidden>
                        {r.detour_seconds === null ? null : <span className={`gu-bar-fill${pct > 80 ? " tight" : ""}`} style={{ width: `${Math.max(4, pct)}%` }} />}
                      </span>
                      <span className="gu-bar-val">{r.detour_seconds === null ? "unknown" : formatDetour(r.detour_seconds).replace(" detour", "")}</span>
                    </button>
                  );
                })}
              </div>
            );
          case "choices":
            return (
              <div key={i} className="gu-choices">
                <p className="bubble agent">{b.question}</p>
                <div className="chips">
                  {b.options.map((o) => (
                    <button key={o.label} type="button" className="chip gu-choice" onClick={() => onAsk(o.ask)}>
                      {o.label}
                    </button>
                  ))}
                </div>
              </div>
            );
          case "actions":
            return (
              <div key={i} className="gu-actions">
                {b.buttons.map((btn) => {
                  const done = btn.action.type === "add_stop" && added(btn.action.place_id);
                  return (
                    <button key={btn.label} type="button" className={btn.action.type === "add_stop" ? "primary" : ""} disabled={done} onClick={() => run(btn.action)}>
                      {done ? "✓ Added to your route" : btn.label}
                    </button>
                  );
                })}
              </div>
            );
          case "map_focus":
            return (
              <p key={i} className="gu-mapnote">
                🗺 {b.ids.length === 1 ? "Highlighted" : `${b.ids.length} places highlighted`} on the map
              </p>
            );
        }
      })}
      <p className="gu-source">{source === "agent" ? "Layout chosen by the agent" : "Layout chosen by the app from these results"}</p>
    </div>
  );
}
