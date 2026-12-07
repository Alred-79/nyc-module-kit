// Generative UI: the agent chooses HOW to show an answer, never WHAT the facts are.
//
// The agent returns a short list of blocks from a fixed catalog. A block names places only by id;
// every rating, grade, date and detour on screen is read from the tool results
// (`recommendations`), not from the agent's text. The app checks every block here and drops
// anything it doesn't recognise, so a bad or injected answer can't put markup, links or
// invented numbers on screen.

export type Row = "detour" | "rating" | "grade" | "inspected" | "independent";

export type UiAction =
  | { type: "ask"; text: string }
  | { type: "add_stop"; place_id: string }
  | { type: "open_tab"; tab: "see" | "discover" };

export type UiBlock =
  /** One or two sentences of plain text. */
  | { type: "text"; text: string }
  /** Info or caution, e.g. "No city inspection on file for 1 place". */
  | { type: "notice"; tone: "info" | "warn"; text: string }
  /** Cards in a list, or a swipeable row when there are several. */
  | { type: "place_cards"; ids: string[]; layout: "list" | "carousel" }
  /** Side-by-side comparison; the agent picks which rows matter for this question. */
  | { type: "compare_table"; ids: string[]; rows: Row[]; highlight: string | null }
  /** Extra walking time of each place against the walker's limit. */
  | { type: "detour_budget"; ids: string[]; limit_seconds: number }
  /** A clarifying question with tappable answers, instead of guessing. */
  | { type: "choices"; question: string; options: { label: string; ask: string }[] }
  /** Next steps the walker can take. add_stop still goes through the confirm dialog. */
  | { type: "actions"; buttons: { label: string; action: UiAction }[] }
  /** Highlights places on the map. */
  | { type: "map_focus"; ids: string[] };

export const LIMITS = { blocks: 6, ids: 5, options: 4, buttons: 3, text: 280, label: 40, ask: 140 } as const;
const ROWS: Row[] = ["detour", "rating", "grade", "inspected", "independent"];

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);

/** Plain one-line text: no control characters, collapsed spaces, capped length. */
function cleanText(v: unknown, max: number): string | null {
  if (typeof v !== "string") return null;
  // eslint-disable-next-line no-control-regex
  const t = v.replace(/[\u0000-\u001f\u007f]/g, " ").replace(/\s+/g, " ").trim();
  return t ? t.slice(0, max) : null;
}

/** Keeps only ids the tools actually returned, without duplicates. */
function cleanIds(v: unknown, known: Set<string>): string[] {
  if (!Array.isArray(v)) return [];
  const out: string[] = [];
  for (const id of v) if (typeof id === "string" && known.has(id) && !out.includes(id)) out.push(id);
  return out.slice(0, LIMITS.ids);
}

function cleanAction(v: unknown, known: Set<string>): UiAction | null {
  if (!isObj(v)) return null;
  if (v.type === "ask") {
    const text = cleanText(v.text, LIMITS.ask);
    return text ? { type: "ask", text } : null;
  }
  if (v.type === "add_stop") return typeof v.place_id === "string" && known.has(v.place_id) ? { type: "add_stop", place_id: v.place_id } : null;
  if (v.type === "open_tab") return v.tab === "see" || v.tab === "discover" ? { type: "open_tab", tab: v.tab } : null;
  return null;
}

function cleanBlock(v: unknown, known: Set<string>): UiBlock | null {
  if (!isObj(v)) return null;
  switch (v.type) {
    case "text": {
      const text = cleanText(v.text, LIMITS.text);
      return text ? { type: "text", text } : null;
    }
    case "notice": {
      const text = cleanText(v.text, LIMITS.text);
      return text ? { type: "notice", tone: v.tone === "warn" ? "warn" : "info", text } : null;
    }
    case "place_cards": {
      const ids = cleanIds(v.ids, known);
      return ids.length ? { type: "place_cards", ids, layout: v.layout === "carousel" && ids.length > 1 ? "carousel" : "list" } : null;
    }
    case "compare_table": {
      const ids = cleanIds(v.ids, known);
      // Keep the agent's order (it puts what matters most first), drop unknown rows and repeats.
      const rows = Array.isArray(v.rows)
        ? (v.rows as unknown[]).filter((r, i, all): r is Row => ROWS.includes(r as Row) && all.indexOf(r) === i)
        : [];
      const highlight = typeof v.highlight === "string" && ids.includes(v.highlight) ? v.highlight : null;
      return ids.length >= 2 && rows.length ? { type: "compare_table", ids, rows, highlight } : null;
    }
    case "detour_budget": {
      const ids = cleanIds(v.ids, known);
      const limit = typeof v.limit_seconds === "number" && Number.isFinite(v.limit_seconds) ? Math.min(1800, Math.max(60, v.limit_seconds)) : null;
      return ids.length && limit ? { type: "detour_budget", ids, limit_seconds: limit } : null;
    }
    case "choices": {
      const question = cleanText(v.question, LIMITS.text);
      const options = (Array.isArray(v.options) ? v.options : [])
        .map((o) => (isObj(o) ? { label: cleanText(o.label, LIMITS.label), ask: cleanText(o.ask, LIMITS.ask) } : null))
        .filter((o): o is { label: string; ask: string } => !!o && !!o.label && !!o.ask)
        .slice(0, LIMITS.options);
      return question && options.length >= 2 ? { type: "choices", question, options } : null;
    }
    case "actions": {
      const buttons = (Array.isArray(v.buttons) ? v.buttons : [])
        .map((b) => (isObj(b) ? { label: cleanText(b.label, LIMITS.label), action: cleanAction(b.action, known) } : null))
        .filter((b): b is { label: string; action: UiAction } => !!b && !!b.label && !!b.action)
        .slice(0, LIMITS.buttons);
      return buttons.length ? { type: "actions", buttons } : null;
    }
    case "map_focus": {
      const ids = cleanIds(v.ids, known);
      return ids.length ? { type: "map_focus", ids } : null;
    }
    default:
      return null; // unknown block types are ignored, never rendered
  }
}

/**
 * Turns whatever the agent sent into blocks the app knows how to draw.
 * Returns [] when nothing usable is left; the caller then shows the classic cards.
 */
export function validateUi(raw: unknown, knownIds: Iterable<string>): UiBlock[] {
  if (!Array.isArray(raw)) return [];
  const known = new Set(knownIds);
  const out: UiBlock[] = [];
  for (const b of raw.slice(0, LIMITS.blocks * 2)) {
    const clean = cleanBlock(b, known);
    if (clean) out.push(clean);
    if (out.length === LIMITS.blocks) break;
  }
  return out;
}
