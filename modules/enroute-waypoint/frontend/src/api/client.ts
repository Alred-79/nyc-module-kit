import { mockApi } from "./mock";
import { liveApi, LIVE_CAPABILITIES } from "./live";

export { ApiError } from "./live";

/**
 * mock = everything simulated in the browser (no backend needed).
 * live = Person 1's backend for Ask and stop confirmation; features it doesn't have yet say so.
 */
export const API_MODE: "mock" | "live" = import.meta.env.VITE_API_MODE === "live" ? "live" : "mock";

export type Capabilities = {
  /** The ✕ on a stop and Undo. */
  removeStop: boolean;
  /** true → "Add stop" asks the agent, which proposes it; the walker then confirms. */
  stopsViaAgent: boolean;
  see: boolean;
  discover: boolean;
  /** true → send every location update to the backend, which applies the 200 m / 2-minute rules. */
  discoverServerGated: boolean;
};

const MOCK_CAPABILITIES: Capabilities = { removeStop: true, stopsViaAgent: false, see: true, discover: true, discoverServerGated: false };

export const capabilities: Capabilities = API_MODE === "live" ? LIVE_CAPABILITIES : MOCK_CAPABILITIES;

const mockWithDecline = { ...mockApi, declineStop: async () => {} };

export const api: typeof liveApi = API_MODE === "live" ? liveApi : (mockWithDecline as unknown as typeof liveApi);
