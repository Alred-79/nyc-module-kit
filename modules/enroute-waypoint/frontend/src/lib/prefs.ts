import type { Preferences } from "../api/types";

export const DEFAULT_PREFS: Preferences = {
  max_detour_seconds: 300,
  hide_known_chains: true,
  likes: [],
  avoid: "",
  min_inspection_grade: null,
};

export const LIKE_OPTIONS = ["coffee", "thai", "pizza", "books", "bakery", "vegetarian-friendly"];

const KEY = "waypoint.prefs.v1";

/** Clamp and clean whatever was stored, so a bad value can never reach the backend. */
export function sanitizePrefs(raw: unknown): Preferences {
  if (!raw || typeof raw !== "object") return { ...DEFAULT_PREFS };
  const r = raw as Partial<Preferences>;
  const detour = typeof r.max_detour_seconds === "number" && Number.isFinite(r.max_detour_seconds) ? r.max_detour_seconds : DEFAULT_PREFS.max_detour_seconds;
  return {
    max_detour_seconds: Math.min(900, Math.max(60, Math.round(detour / 60) * 60)),
    hide_known_chains: typeof r.hide_known_chains === "boolean" ? r.hide_known_chains : DEFAULT_PREFS.hide_known_chains,
    likes: Array.isArray(r.likes) ? r.likes.filter((x): x is string => typeof x === "string" && LIKE_OPTIONS.includes(x)) : [],
    avoid: typeof r.avoid === "string" ? r.avoid.slice(0, 120) : "",
    min_inspection_grade: r.min_inspection_grade === "A" || r.min_inspection_grade === "B" ? r.min_inspection_grade : null,
  };
}

/** Preferences stay on this phone only. Storage can be missing (private mode), so failures are ignored. */
export function loadPrefs(): Preferences {
  try {
    const text = localStorage.getItem(KEY);
    return sanitizePrefs(text ? JSON.parse(text) : null);
  } catch {
    return { ...DEFAULT_PREFS };
  }
}

export function savePrefs(p: Preferences): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(p));
  } catch {
    /* not saved; the app still works for this visit */
  }
}
