/**
 * Types for the group matcher. Ported from modules/borough-buddy/matching.py and
 * onboarding.py (the Python module stays in place; keep the two in step).
 *
 * A MatchProfile holds PRIVATE fields (home point, slots, blocks). They never leave
 * the matching folder: a CandidateGroup carries only ids, shared tags, shared slots,
 * scores and a coarse meeting area.
 */

export type Day = 'mon' | 'tue' | 'wed' | 'thu' | 'fri' | 'sat' | 'sun';
export type Part = 'morning' | 'afternoon' | 'evening';
/** e.g. "sat-morning". */
export type Slot = `${Day}-${Part}`;

export interface LatLon {
  lat: number;
  lon: number;
}

/** "any" means no preference; the server maps indoorOutdoor "either" to it. */
export type Vibe = string;

export interface MatchProfile {
  id: string;
  /** Attested adult. The server has no birth date, only an 18+ attestation. */
  adult: boolean;
  /** Opted in to planning and agreed to meetup invites. */
  optedIn: boolean;
  suspended?: boolean;
  /** Building (or, until buildings exist, the user's public area) point. Never an apartment. */
  home: LatLon;
  /** Walking limit converted to km from the home point. */
  maxTravelKm: number;
  interests: string[];
  availability: Slot[];
  vibe: Vibe;
  budgetMax: number;
  /** Hard venue requirements such as "step-free". */
  accessibility: string[];
  /** Largest group this person will join (capped at MAX_SIZE). */
  maxGroupSize: number;
  /** Ids this person blocked. Blocks are honoured both ways. */
  blocked: string[];
  /** Members must share a building when profiles carry one. */
  buildingId?: string | null;
}

export interface ScoreBreakdown {
  proximity: number;
  interests: number;
  availability: number;
  social: number;
  budget: number;
  total: number;
}

export interface CandidateGroup {
  candidateId: string;
  memberIds: string[];
  activityTags: string[];
  timeSlots: Slot[];
  scores: ScoreBreakdown;
  budgetMax: number;
  /** Centre of members' home points rounded to ~500 m, so no home can be worked out. */
  meetingArea: LatLon;
  /** Union of members' accessibility needs; every one is a hard venue requirement. */
  accessibilityNeeds: string[];
}

export interface MatchOptions {
  minScore?: number;
  maxSize?: number;
  /**
   * Extra hard rule checked on trial groups of MIN_SIZE+ people. `final` is true for the
   * finished group. Return false to reject. Used for "has a suitable venue" and for
   * rules that apply only to the finished cohort.
   */
  eligibleGroup?: (candidate: CandidateGroup, final: boolean) => boolean;
  /** Pairs of ids that must not be placed together (e.g. a block or active conflict). */
  forbiddenPairs?: Iterable<readonly [string, string]>;
  /**
   * Build this person's group first (when they asked for a group). Default order starts
   * with the people who have the fewest options. Hard rules and scoring are unchanged.
   */
  seedFirst?: string;
}
