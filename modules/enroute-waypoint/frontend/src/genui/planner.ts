// Picks a generative layout from the request and the results. Used by the mock backend (standing in for the agent)
// and by the app when the real backend sends no `ui` yet. The agent would call a `show_ui` tool (see GENUI.md).
import type { Recommendation } from "../api/types";
import type { UiBlock } from "./schema";
import { detourKey } from "../lib/format";

const VAGUE = /^(i'?m )?(hungry|starving|food|something (to eat|nice|good)|somewhere|anything|surprise me|lunch|dinner|snack)[.!?]*$/i;

export function isVague(message: string): boolean {
  return VAGUE.test(message.trim());
}

export const CLARIFY: UiBlock[] = [
  {
    type: "choices",
    question: "Happy to find something on the way. What are you in the mood for?",
    options: [
      { label: "🍜 Thai", ask: "Independent Thai within 5 minutes" },
      { label: "☕ Coffee", ask: "A local coffee shop, not a chain" },
      { label: "🍕 Quick slice", ask: "Pizza, I'm in a hurry" },
      { label: "📚 Browse books", ask: "An independent bookstore on the way" },
    ],
  },
];

const best = (recs: Recommendation[]) =>
  [...recs].sort(
    (a, b) =>
      Number(a.is_known_chain) - Number(b.is_known_chain) ||
      Number(b.municipal_data_available) - Number(a.municipal_data_available) ||
      (b.rating ?? 0) - (a.rating ?? 0) ||
      detourKey(a) - detourKey(b),
  )[0];

export function planUi(message: string, recs: Recommendation[], limitSeconds: number): UiBlock[] {
  const m = message.toLowerCase();
  const ids = recs.map((r) => r.place_id);
  const blocks: UiBlock[] = [];

  if (!recs.length) {
    return [
      { type: "notice", tone: "info", text: `Nothing fits within ${Math.round(limitSeconds / 60)} extra minutes.` },
      {
        type: "choices",
        question: "Want me to widen the search?",
        options: [
          { label: "Allow 10 minutes", ask: `${message}, within 10 minutes` },
          { label: "Something else", ask: "Something to eat" },
        ],
      },
    ];
  }

  const top = best(recs);
  const missing = recs.filter((r) => !r.municipal_data_available).length;
  const wantsCompare = /(compare|which|vs\.?|versus|better|best)/.test(m);
  const wantsQuick = /(hurry|quick|fast|rush|late|short)/.test(m);
  const wantsClean = /(clean|inspect|grade|hygiene|safe)/.test(m);

  if ((wantsCompare || wantsClean) && recs.length === 1) {
    // Nothing to compare against: say so and show the one place.
    blocks.push({ type: "text", text: `Only one place fits: ${top.name}.` });
    blocks.push({ type: "place_cards", ids, layout: "list" });
  } else if (wantsCompare || wantsClean) {
    blocks.push({ type: "text", text: wantsClean ? "Here's how their latest city inspections stack up." : `Side by side. ${top.name} looks like the best fit.` });
    blocks.push({
      type: "compare_table",
      ids,
      rows: wantsClean ? ["grade", "inspected", "detour"] : ["detour", "rating", "grade", "independent"],
      highlight: top.place_id,
    });
  } else if (wantsQuick) {
    blocks.push({ type: "text", text: `Fastest first. ${recs.length === 1 ? "One option" : `${recs.length} options`} fit your time.` });
    blocks.push({ type: "detour_budget", ids: [...recs].sort((a, b) => detourKey(a) - detourKey(b)).map((r) => r.place_id), limit_seconds: limitSeconds });
    blocks.push({ type: "place_cards", ids: [[...recs].sort((a, b) => detourKey(a) - detourKey(b))[0].place_id], layout: "list" });
  } else {
    blocks.push({ type: "text", text: `${recs.length === 1 ? "One place fits" : `${recs.length} places fit`}. Swipe to see them all.` });
    blocks.push({ type: "place_cards", ids, layout: recs.length > 1 ? "carousel" : "list" });
  }

  if (missing) {
    blocks.push({ type: "notice", tone: "warn", text: `${missing === 1 ? "1 place has" : `${missing} places have`} no city inspection record yet.` });
  }
  blocks.push({ type: "map_focus", ids });
  blocks.push({
    type: "actions",
    buttons: [
      { label: `Add ${top.name}`, action: { type: "add_stop", place_id: top.place_id } },
      ...(wantsCompare || wantsClean || recs.length < 2 ? [] : [{ label: "Compare them", action: { type: "ask" as const, text: `Compare these: ${message}` } }]),
      { label: "Show me the next step", action: { type: "open_tab", tab: "see" } },
    ],
  });
  return blocks;
}

/** Layout for any answer: ask back when the request is vague and nothing was found, else plan from results. */
export function layoutFor(message: string, recs: Recommendation[], limitSeconds: number): UiBlock[] {
  return !recs.length && isVague(message) ? CLARIFY : planUi(message, recs, limitSeconds);
}
