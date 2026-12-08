/**
 * Turn a server User row into a matcher profile, applying the onboarding hard rules
 * first. TypeScript counterpart of modules/borough-buddy/onboarding.py, adapted to the
 * Prisma User model:
 *
 *   adult    -> ageEligible22To35 attestation (no birth date is collected)
 *   consent  -> onboardingCompleted AND meetupInviteConsent
 *   blocks   -> blockedUserIds, honoured both ways by the engine
 *   time     -> availability {day, block}[] become "sat-morning" style slots
 *   walking  -> maxWalkMinutes x 80 m, measured from the user's public area point
 *   access   -> accessibility needs become hard venue requirements
 *   size     -> preferredGroupSize is the largest group the person will join
 *
 * The home point is the centre of the user's public East Village area (the server
 * stores no coordinates, and never a street address), so the matcher's 500 m
 * meeting-area rounding cannot reveal anything about where anyone lives.
 */
import { MIN_INTERESTS } from '../contracts';
import { parseJson } from '../json';
import { ALL_SLOTS, MAX_SIZE, MIN_SIZE } from './engine';
import type { LatLon, MatchProfile, Slot } from './types';

export const WALK_METRES_PER_MINUTE = 80; // same pace as onboarding.py

/**
 * Approximate public centre points of the pilot areas (NeighborhoodAreaSchema).
 * Landmark-level only: Tompkins Square Park, Astor Place, etc.
 */
export const AREA_POINTS: Record<string, LatLon> = {
  alphabet_city: { lat: 40.7245, lon: -73.9785 },
  tompkins_square: { lat: 40.7265, lon: -73.9815 },
  st_marks: { lat: 40.7290, lon: -73.9870 },
  astor_place: { lat: 40.7298, lon: -73.9912 },
  cooper_square: { lat: 40.7275, lon: -73.9910 },
  east_village_north: { lat: 40.7310, lon: -73.9840 },
};

export const ACCESSIBILITY_NEEDS = ['step-free', 'low-sensory', 'hearing-support', 'nearby-restroom'] as const;

/** The User fields matching reads. Everything else on the row is ignored. */
export interface MatchableUser {
  id: string;
  ageEligible22To35: boolean;
  onboardingCompleted: boolean;
  meetupInviteConsent: boolean;
  area: string | null;
  availability: string; // JSON {day, block}[]
  preferredGroupSize: number;
  maxWalkMinutes: number;
  indoorOutdoor: string;
  blockedUserIds: string; // JSON string[]
  interests: { id: string }[];
}

export interface ProfileExtras {
  /** Not on the User model yet; pass when onboarding collects it. */
  accessibilityNeeds?: string[];
  buildingId?: string | null;
  suspended?: boolean;
}

/** Thrown when a user cannot become a matching profile. `code` is safe to log. */
export class OnboardingRejected extends Error {
  constructor(readonly code: string) {
    super(code);
    this.name = 'OnboardingRejected';
  }
}

const SLOT_SET = new Set<string>(ALL_SLOTS);

export function availabilitySlots(raw: string): Slot[] {
  const windows = parseJson<unknown>(raw, null);
  if (!Array.isArray(windows)) throw new OnboardingRejected('invalid_availability');
  const slots = new Set<string>();
  for (const w of windows) {
    const slot = `${(w as { day?: unknown })?.day}-${(w as { block?: unknown })?.block}`;
    if (!SLOT_SET.has(slot)) throw new OnboardingRejected('invalid_availability');
    slots.add(slot);
  }
  return ALL_SLOTS.filter((s) => slots.has(s));
}

export function profileFromUser(user: MatchableUser, extras: ProfileExtras = {}): MatchProfile {
  // Hard rules first: nothing below runs for someone who cannot be matched.
  if (user.ageEligible22To35 !== true) throw new OnboardingRejected('adult_attestation_required');
  if (user.onboardingCompleted !== true || user.meetupInviteConsent !== true) {
    throw new OnboardingRejected('not_opted_in');
  }
  const home = user.area ? AREA_POINTS[user.area] : undefined;
  if (!home) throw new OnboardingRejected('no_area');

  const interests = [...new Set(user.interests.map((i) => i.id))].sort();
  if (interests.length < MIN_INTERESTS) throw new OnboardingRejected('invalid_interests');
  const availability = availabilitySlots(user.availability);
  if (availability.length === 0) throw new OnboardingRejected('no_matchable_time');
  if (!Number.isInteger(user.maxWalkMinutes) || user.maxWalkMinutes < 5 || user.maxWalkMinutes > 30) {
    throw new OnboardingRejected('invalid_walk_limit');
  }
  if (!Number.isInteger(user.preferredGroupSize) || user.preferredGroupSize < MIN_SIZE) {
    throw new OnboardingRejected('invalid_group_size');
  }
  const needs = extras.accessibilityNeeds ?? [];
  if (needs.some((n) => !(ACCESSIBILITY_NEEDS as readonly string[]).includes(n))) {
    throw new OnboardingRejected('invalid_accessibility');
  }
  const blocked = parseJson<unknown>(user.blockedUserIds, []);
  if (!Array.isArray(blocked) || blocked.some((b) => typeof b !== 'string')) {
    throw new OnboardingRejected('invalid_blocks');
  }

  return {
    id: user.id,
    adult: true,
    optedIn: true,
    suspended: Boolean(extras.suspended),
    home: { ...home },
    maxTravelKm: Math.round(user.maxWalkMinutes * WALK_METRES_PER_MINUTE * 0.1) / 100,
    interests,
    availability,
    vibe: user.indoorOutdoor === 'either' ? 'any' : user.indoorOutdoor,
    budgetMax: 0, // every Borough Buddy meetup is free
    accessibility: [...new Set(needs)].sort(),
    maxGroupSize: Math.min(user.preferredGroupSize, MAX_SIZE),
    blocked: [...new Set(blocked as string[])].filter((b) => b !== user.id).sort(),
    buildingId: extras.buildingId ?? null,
  };
}
