/**
 * Form groups of 4-6 compatible neighbours. Deterministic: same input, same output.
 * TypeScript port of modules/borough-buddy/matching.py (find_candidate_groups).
 *
 * Score weights (out of 100): proximity 35, interests 25, availability 25, social 10,
 * budget 5.
 *
 * Hard rules, checked before any scoring (a group breaking one is never suggested):
 *  - every member is an attested adult, opted in and not suspended
 *  - every member shares a building, when profiles carry buildingId
 *  - the group is no larger than any member's own maxGroupSize
 *  - all members share at least one free time slot
 *  - every member can walk to the group's meeting area within their limit
 *  - nobody in the group has blocked anybody else in it (either direction)
 *  - explicit forbidden pairs are never placed together
 *  - group size is between MIN_SIZE and MAX_SIZE
 */
import type {
  CandidateGroup,
  Day,
  LatLon,
  MatchOptions,
  MatchProfile,
  Part,
  ScoreBreakdown,
  Slot,
} from './types';

export const DAYS: readonly Day[] = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];
export const PARTS: readonly Part[] = ['morning', 'afternoon', 'evening'];
export const ALL_SLOTS: readonly Slot[] = DAYS.flatMap((d) => PARTS.map((p) => `${d}-${p}` as Slot));

export const WEIGHTS = { proximity: 35, interests: 25, availability: 25, social: 10, budget: 5 } as const;
type Part5 = keyof typeof WEIGHTS;
const SCORE_PARTS = Object.keys(WEIGHTS) as Part5[];
export const MIN_SIZE = 4;
export const MAX_SIZE = 6;
export const MIN_SCORE = 40;
/** Degrees, about 500 m, so homes cannot be worked out from the meeting area. */
const AREA_ROUNDING = 0.005;

export function distanceKm(a: LatLon, b: LatLon): number {
  const rad = Math.PI / 180;
  const dLat = (b.lat - a.lat) * rad;
  const dLon = (b.lon - a.lon) * rad;
  const h =
    Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.sqrt(h));
}

function centre(points: LatLon[]): LatLon {
  return {
    lat: points.reduce((s, p) => s + p.lat, 0) / points.length,
    lon: points.reduce((s, p) => s + p.lon, 0) / points.length,
  };
}

/** Why a person cannot be matched at all, or null if they can. Safe to log. */
export function ineligibleReason(r: MatchProfile): string | null {
  if (!r.adult) return 'not an attested adult';
  if (!r.optedIn) return 'not opted in';
  if (r.suspended) return 'suspended';
  if (r.availability.length === 0) return 'no free time slots';
  return null;
}

class Person {
  readonly id: string;
  readonly interests: Set<string>;
  readonly slots: Set<Slot>;
  readonly blocked: Set<string>;
  constructor(readonly r: MatchProfile) {
    this.id = r.id;
    this.interests = new Set(r.interests);
    this.slots = new Set(r.availability);
    this.blocked = new Set(r.blocked);
  }
}

function pairKey(a: string, b: string): string {
  return a < b ? `${a}\u0000${b}` : `${b}\u0000${a}`;
}

function blocks(a: Person, b: Person): boolean {
  return a.blocked.has(b.id) || b.blocked.has(a.id);
}

function sharedSlots(members: Person[]): Slot[] {
  return ALL_SLOTS.filter((s) => members.every((m) => m.slots.has(s)));
}

function sizeCap(members: Person[]): number {
  return Math.min(MAX_SIZE, ...members.map((m) => m.r.maxGroupSize ?? MAX_SIZE));
}

function sameBuilding(a: Person, b: Person): boolean {
  return (a.r.buildingId ?? null) === (b.r.buildingId ?? null);
}

function pairScores(a: Person, b: Person): Record<Part5, number> {
  const limit = Math.min(a.r.maxTravelKm, b.r.maxTravelKm) || 0.1;
  const proximity = Math.max(0, 1 - distanceKm(a.r.home, b.r.home) / (2 * limit));
  let common = 0;
  for (const t of a.interests) if (b.interests.has(t)) common += 1;
  const union = a.interests.size + b.interests.size - common;
  const interests = union ? common / union : 0;
  let overlap = 0;
  for (const s of a.slots) if (b.slots.has(s)) overlap += 1;
  const smaller = Math.min(a.slots.size, b.slots.size);
  const availability = smaller ? overlap / smaller : 0;
  const va = a.r.vibe || 'any';
  const vb = b.r.vibe || 'any';
  const social = va === vb ? 1 : va === 'any' || vb === 'any' ? 0.75 : 0;
  const top = Math.max(a.r.budgetMax, b.r.budgetMax);
  const budget = top ? 1 - Math.abs(a.r.budgetMax - b.r.budgetMax) / top : 1;
  return { proximity, interests, availability, social, budget };
}

const round1 = (x: number) => Math.floor(x * 10 + 0.5) / 10;

class ScoreCache {
  private pairs = new Map<string, Record<Part5, number>>();
  pair(a: Person, b: Person) {
    const key = pairKey(a.id, b.id);
    let s = this.pairs.get(key);
    if (!s) {
      s = pairScores(a, b);
      this.pairs.set(key, s);
    }
    return s;
  }
  /** Average of all pair scores, weighted, from 0 to 100. */
  group(members: Person[]): ScoreBreakdown {
    const sums: Record<Part5, number> = { proximity: 0, interests: 0, availability: 0, social: 0, budget: 0 };
    let n = 0;
    for (let i = 0; i < members.length; i++) {
      for (let j = i + 1; j < members.length; j++) {
        const s = this.pair(members[i]!, members[j]!);
        for (const k of SCORE_PARTS) sums[k] += s[k];
        n += 1;
      }
    }
    const out = {} as ScoreBreakdown;
    for (const k of SCORE_PARTS) out[k] = round1((100 * sums[k]) / n);
    out.total = round1(SCORE_PARTS.reduce((t, k) => t + (WEIGHTS[k] * sums[k]) / n, 0));
    return out;
  }
}

function withinReach(members: Person[]): boolean {
  const mid = centre(members.map((m) => m.r.home));
  return members.every((m) => distanceKm(m.r.home, mid) <= m.r.maxTravelKm);
}

/** The first hard rule a group breaks, or null if it passes them all. */
export function groupViolation(
  residents: MatchProfile[],
  forbiddenPairs: Iterable<readonly [string, string]> = [],
): string | null {
  if (residents.length < MIN_SIZE || residents.length > MAX_SIZE) {
    return `size must be ${MIN_SIZE}-${MAX_SIZE}`;
  }
  for (const r of residents) {
    const reason = ineligibleReason(r);
    if (reason) return `${r.id} is ${reason}`;
  }
  const members = residents.map((r) => new Person(r));
  if (new Set(residents.map((r) => r.buildingId ?? null)).size > 1) {
    return 'members are in different buildings';
  }
  if (members.length > sizeCap(members)) return 'group is larger than a member allows';
  const forbidden = new Set([...forbiddenPairs].map(([a, b]) => pairKey(a, b)));
  for (let i = 0; i < members.length; i++) {
    for (let j = i + 1; j < members.length; j++) {
      if (blocks(members[i]!, members[j]!)) return 'a member has blocked another';
      if (forbidden.has(pairKey(members[i]!.id, members[j]!.id))) {
        return 'a pair is forbidden';
      }
    }
  }
  if (sharedSlots(members).length === 0) return 'no shared time slot';
  const mid = centre(residents.map((r) => r.home));
  for (const r of residents) {
    if (distanceKm(r.home, mid) > r.maxTravelKm) return `meeting area is too far for ${r.id}`;
  }
  return null;
}

function activityTags(members: Person[], limit = 3): string[] {
  const counts = new Map<string, number>();
  for (const m of members) for (const t of m.interests) counts.set(t, (counts.get(t) ?? 0) + 1);
  return [...counts.entries()]
    .filter(([, c]) => c * 2 >= members.length)
    .sort((x, y) => y[1] - x[1] || (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0))
    .slice(0, limit)
    .map(([t]) => t);
}

/** FNV-1a, two passes, identical to matching.py so candidate ids match across apps. */
export function stableHash(text: string): string {
  let out = '';
  for (const seed of [0x811c9dc5, 0x01000193]) {
    let h = seed;
    for (const ch of text) {
      h ^= ch.codePointAt(0)!;
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    out += h.toString(16).padStart(8, '0');
  }
  return out.slice(0, 12);
}

function roundArea(x: number): number {
  return Math.round(Math.round(x / AREA_ROUNDING) * AREA_ROUNDING * 1000) / 1000;
}

function build(members: Person[], cache: ScoreCache): CandidateGroup {
  const memberIds = members.map((m) => m.id).sort();
  const mid = centre(members.map((m) => m.r.home));
  return {
    candidateId: `cg_${stableHash(memberIds.join(','))}`,
    memberIds,
    activityTags: activityTags(members),
    timeSlots: sharedSlots(members),
    scores: cache.group(members),
    budgetMax: Math.min(...members.map((m) => m.r.budgetMax)),
    meetingArea: { lat: roundArea(mid.lat), lon: roundArea(mid.lon) },
    accessibilityNeeds: [...new Set(members.flatMap((m) => m.r.accessibility))].sort(),
  };
}

const byId = (a: { id: string }, b: { id: string }) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);

/**
 * Suggest non-overlapping groups of 4-6 people, best first. Each person appears in at
 * most one group; people who cannot be placed are left out (see `unmatched`).
 */
export function findCandidateGroups(residents: MatchProfile[], options: MatchOptions = {}): CandidateGroup[] {
  const minScore = options.minScore ?? MIN_SCORE;
  const maxSize = Math.max(MIN_SIZE, Math.min(options.maxSize ?? MAX_SIZE, MAX_SIZE));
  const eligibleGroup = options.eligibleGroup;
  const forbidden = [...(options.forbiddenPairs ?? [])];
  const forbiddenKeys = new Set(forbidden.map(([a, b]) => pairKey(a, b)));

  const pool = [...residents].sort(byId).filter((r) => ineligibleReason(r) === null).map((r) => new Person(r));
  const pairOk = (a: Person, b: Person) =>
    !blocks(a, b) &&
    !forbiddenKeys.has(pairKey(a.id, b.id)) &&
    sameBuilding(a, b) &&
    [...a.slots].some((s) => b.slots.has(s)) &&
    distanceKm(a.r.home, b.r.home) <= a.r.maxTravelKm + b.r.maxTravelKm;

  const friends = new Map<string, Person[]>(pool.map((p) => [p.id, []]));
  for (let i = 0; i < pool.length; i++) {
    for (let j = i + 1; j < pool.length; j++) {
      if (pairOk(pool[i]!, pool[j]!)) {
        friends.get(pool[i]!.id)!.push(pool[j]!);
        friends.get(pool[j]!.id)!.push(pool[i]!);
      }
    }
  }

  const cache = new ScoreCache();
  const taken = new Set<string>();
  const groups: CandidateGroup[] = [];
  // Start with the people who have the fewest options, so they are not left out.
  const seeds = [...pool].sort(
    (a, b) =>
      Number(b.id === options.seedFirst) - Number(a.id === options.seedFirst) ||
      friends.get(a.id)!.length - friends.get(b.id)!.length ||
      byId(a, b),
  );
  for (const seed of seeds) {
    if (taken.has(seed.id)) continue;
    const group = [seed];
    while (group.length < Math.min(maxSize, sizeCap(group))) {
      let best: Person | null = null;
      let bestTotal = -1;
      for (const c of friends.get(seed.id)!) {
        if (taken.has(c.id) || group.includes(c)) continue;
        if (group.some((m) => !pairOk(c, m))) continue;
        const trial = [...group, c];
        if (trial.length > sizeCap(trial)) continue;
        if (sharedSlots(trial).length === 0 || !withinReach(trial)) continue;
        const total = cache.group(trial).total;
        if (total <= bestTotal) continue;
        if (eligibleGroup && trial.length >= MIN_SIZE && !eligibleGroup(build(trial, cache), false)) continue;
        best = c; // ties keep the smaller id (friends are in id order)
        bestTotal = total;
      }
      if (!best) break;
      if (group.length >= MIN_SIZE && bestTotal < minScore) break;
      group.push(best);
    }
    if (group.length >= MIN_SIZE && groupViolation(group.map((m) => m.r), forbidden) === null) {
      const candidate = build(group, cache);
      if (candidate.scores.total >= minScore && (!eligibleGroup || eligibleGroup(candidate, true))) {
        groups.push(candidate);
        for (const id of candidate.memberIds) taken.add(id);
      }
    }
  }

  return groups.sort(
    (a, b) =>
      b.scores.total - a.scores.total ||
      (a.candidateId < b.candidateId ? -1 : a.candidateId > b.candidateId ? 1 : 0),
  );
}

/** Who was not placed in a group, and why. For the team's debugging, never for users. */
export function unmatched(residents: MatchProfile[], groups: CandidateGroup[]): Record<string, string> {
  const placed = new Set(groups.flatMap((g) => g.memberIds));
  const out: Record<string, string> = {};
  for (const r of residents) {
    if (!placed.has(r.id)) out[r.id] = ineligibleReason(r) ?? 'no compatible group nearby right now';
  }
  return out;
}
