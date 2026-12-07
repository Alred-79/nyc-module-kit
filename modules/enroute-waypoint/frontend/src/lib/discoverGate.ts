import type { LatLng } from "../api/types";
import { distanceM } from "./geo";

/**
 * Phone-side copy of Person 3's trigger rules (intelligence/triggers.py), so a GPS update
 * never calls the backend, let alone a model, unless the same rules would pass there too:
 *
 * - only when opted in and a route is active
 * - the first fix only records a starting point
 * - the walker must have moved 200 m since the last check
 * - at least 2 minutes since the last suggestion actually shown
 *
 * Keep these numbers in step with DEFAULT_MOVEMENT_METERS and DEFAULT_COOLDOWN_SECONDS there.
 */
export type GateSettings = { movementMeters: number; cooldownSeconds: number };

export const DEFAULT_GATE: GateSettings = { movementMeters: 200, cooldownSeconds: 120 };

export type GateState = {
  optedIn: boolean;
  navigationActive: boolean;
  lastCheckPosition: LatLng | null;
  /** Seconds (epoch), like the backend. */
  lastSuggestionTime: number | null;
};

export const initialGate = (optedIn = false, navigationActive = false): GateState => ({
  optedIn,
  navigationActive,
  lastCheckPosition: null,
  lastSuggestionTime: null,
});

export type GateDecision =
  | { action: "skip"; reason: string }
  | { action: "baseline"; reason: string }
  | { action: "check"; reason: string };

export function decideDiscover(
  state: GateState,
  position: LatLng | null,
  nowSeconds: number,
  settings: GateSettings = DEFAULT_GATE,
): GateDecision {
  if (!state.optedIn) return { action: "skip", reason: "Discover is off" };
  if (!state.navigationActive) return { action: "skip", reason: "Start a route first" };
  if (!position) return { action: "skip", reason: "Waiting for your location" };
  if (!state.lastCheckPosition) return { action: "baseline", reason: "Starting point saved. Suggestions begin after you walk a bit." };
  if (state.lastSuggestionTime !== null) {
    const waited = nowSeconds - state.lastSuggestionTime;
    if (waited < settings.cooldownSeconds) {
      return { action: "skip", reason: `Next suggestion possible in ${Math.ceil(settings.cooldownSeconds - waited)} s` };
    }
  }
  const moved = distanceM(state.lastCheckPosition, position);
  if (moved < settings.movementMeters) {
    return { action: "skip", reason: `Walked ${Math.round(moved)} of ${settings.movementMeters} m since the last check` };
  }
  return { action: "check", reason: `Walked ${Math.round(moved)} m, checking nearby` };
}

/** After a baseline or a completed check, the current position becomes the new reference. */
export const recordCheck = (state: GateState, position: LatLng): GateState => ({ ...state, lastCheckPosition: position });

/** Only a suggestion that was actually shown starts the cooldown. */
export const recordSuggestion = (state: GateState, nowSeconds: number): GateState => ({ ...state, lastSuggestionTime: nowSeconds });
