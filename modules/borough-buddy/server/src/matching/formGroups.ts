/**
 * Group formation for the Express server: the function the "form a new group, then
 * create an event" route calls. Pure core (`planNewGroups`) plus a Prisma loader /
 * writer (`formNewGroups`).
 *
 * Rules on top of the engine's hard rules (mirrors service.py):
 *  - min pool: no group forms until MIN_OPTED_IN people are eligible, unless every
 *    eligible person is a demo resident and demo exemption is on; the exemption is logged
 *  - people who already share a group are never placed together again
 *  - accessibility needs are hard venue requirements: a group forms only if at least one
 *    place supports every need any member has
 *
 * Privacy: the result carries ids, shared tags, shared slots, scores and a ~500 m meeting
 * area. Never home points, anyone's full schedule, blocks, or feedback. The `log` is for
 * the team's debugging and contains only counts and safe rejection codes.
 */
import type { PrismaClient } from '@prisma/client';

import { findCandidateGroups } from './engine';
import { OnboardingRejected, profileFromUser, type MatchableUser, type ProfileExtras } from './onboarding';
import type { CandidateGroup, MatchProfile } from './types';

export const MIN_OPTED_IN = 15;

export interface PlaceAccess {
  id: string;
  /** Accessibility needs the place is confirmed to meet, e.g. "step-free". */
  supports: string[];
}

export interface PlanInput {
  users: (MatchableUser & { isDemo?: boolean })[];
  /** Existing groups, as member id lists. Pairs inside one are never re-grouped. */
  existingGroups: string[][];
  places: PlaceAccess[];
  extras?: Record<string, ProfileExtras>;
  /** Let an all-demo pool skip the min-pool rule. Logged when used. */
  allowDemoExemption?: boolean;
  minOptedIn?: number;
}

export interface PlannedGroup extends CandidateGroup {
  /** Places that meet every member's accessibility needs (all places when none). */
  placeIds: string[];
}

export interface PlanResult {
  groups: PlannedGroup[];
  log: string[];
}

function placesFor(needs: string[], places: PlaceAccess[]): string[] {
  return places.filter((p) => needs.every((n) => p.supports.includes(n))).map((p) => p.id);
}

export function planNewGroups(input: PlanInput): PlanResult {
  const log: string[] = [];
  const minOptedIn = input.minOptedIn ?? MIN_OPTED_IN;
  const profiles: MatchProfile[] = [];
  const rejected: Record<string, number> = {};
  const demo = new Map(input.users.map((u) => [u.id, Boolean(u.isDemo)]));

  for (const user of input.users) {
    try {
      profiles.push(profileFromUser(user, input.extras?.[user.id]));
    } catch (error) {
      if (!(error instanceof OnboardingRejected)) throw error;
      rejected[error.code] = (rejected[error.code] ?? 0) + 1;
    }
  }
  for (const [code, n] of Object.entries(rejected).sort()) log.push(`skipped ${n}: ${code}`);

  if (profiles.length < minOptedIn) {
    const allDemo = profiles.length > 0 && profiles.every((p) => demo.get(p.id));
    if (input.allowDemoExemption && allDemo) {
      log.push(`demo pool of ${profiles.length}, exempt from the ${minOptedIn}-person rule`);
    } else {
      log.push(`${profiles.length} of ${minOptedIn} opted in, no group yet`);
      return { groups: [], log };
    }
  }

  const forbiddenPairs: [string, string][] = [];
  for (const members of input.existingGroups) {
    for (let i = 0; i < members.length; i++) {
      for (let j = i + 1; j < members.length; j++) forbiddenPairs.push([members[i]!, members[j]!]);
    }
  }

  const groups = findCandidateGroups(profiles, {
    forbiddenPairs,
    eligibleGroup: (candidate) => placesFor(candidate.accessibilityNeeds, input.places).length > 0,
  }).map((g) => ({ ...g, placeIds: placesFor(g.accessibilityNeeds, input.places) }));

  log.push(`${groups.length} new group(s) from ${profiles.length} eligible people`);
  return { groups, log };
}

export interface FormOptions {
  /** Write Group + GroupMember rows. Default false (dry run). */
  persist?: boolean;
  allowDemoExemption?: boolean;
  minOptedIn?: number;
}

export interface FormedGroup {
  groupId: string | null;
  name: string;
  candidate: PlannedGroup;
}

/**
 * Load users, groups and places from the database, plan new groups, and optionally
 * save them. Returns the new groups so the caller can plan an event for each (e.g. with
 * the agent planner).
 */
export async function formNewGroups(
  prisma: PrismaClient,
  options: FormOptions = {},
): Promise<{ groups: FormedGroup[]; log: string[] }> {
  const [users, existing, places] = await Promise.all([
    prisma.user.findMany({ include: { interests: { select: { id: true } } } }),
    prisma.group.findMany({ select: { members: { select: { userId: true } } } }),
    prisma.place.findMany({ select: { id: true } }),
  ]);

  const plan = planNewGroups({
    users,
    existingGroups: existing.map((g) => g.members.map((m) => m.userId)),
    // The Place model has no structured accessibility yet, so no place is confirmed for
    // any need: groups with a need wait for curator review, as in the Python module.
    places: places.map((p) => ({ id: p.id, supports: [] })),
    allowDemoExemption: options.allowDemoExemption,
    minOptedIn: options.minOptedIn,
  });

  const groups: FormedGroup[] = [];
  for (const candidate of plan.groups) {
    const name = groupName(candidate);
    let groupId: string | null = null;
    if (options.persist) {
      groupId = `grp_${candidate.candidateId.slice(3)}`;
      await prisma.group.upsert({
        where: { id: groupId },
        update: {},
        create: {
          id: groupId,
          name,
          members: { create: candidate.memberIds.map((userId) => ({ userId })) },
        },
      });
    }
    groups.push({ groupId, name, candidate });
  }
  return { groups, log: plan.log };
}

function groupName(g: CandidateGroup): string {
  const tag = g.activityTags[0];
  if (!tag) return 'New neighbours';
  const label = tag.replace(/_/g, ' ');
  return `${label.charAt(0).toUpperCase()}${label.slice(1)} crew`;
}
