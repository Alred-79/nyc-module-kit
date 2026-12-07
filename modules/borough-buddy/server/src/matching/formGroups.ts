/**
 * Group formation for the Express server: the function the "form a new group, then
 * create an event" route calls. Pure core (`planNewGroups`) plus a Prisma loader /
 * writer (`formNewGroups`).
 *
 * Rules on top of the engine's hard rules (mirrors service.py):
 *  - min pool: no group forms until MIN_OPTED_IN people are eligible, unless every
 *    eligible person is a demo resident and demo exemption is on; the exemption is logged
 *  - past groupmates may join a fresh mix, but an entire old group is never recreated
 *  - accessibility needs are hard venue requirements: a group forms only if at least one
 *    place supports every need any member has
 *
 * Privacy: the result carries ids, shared tags, shared slots, scores and a ~500 m meeting
 * area. Never home points, anyone's full schedule, blocks, or feedback. The `log` is for
 * the team's debugging and contains only counts and safe rejection codes.
 */
import type { PrismaClient } from '@prisma/client';
import { z } from 'zod';
import { createDeepAgent } from 'deepagents';
import { toolStrategy } from 'langchain';

import { findCandidateGroups } from './engine';
import { buildAgenticContext } from './agenticContext';
import { OnboardingRejected, profileFromUser, type MatchableUser, type ProfileExtras } from './onboarding';
import type { CandidateGroup, MatchProfile } from './types';
import { createPlannerModel } from '../agent/model';
import { randomId } from '../ids';
import { planEvent, type PlanningGroup } from '../agent/planner';

export const MIN_OPTED_IN = 15;

export { buildAgenticContext } from './agenticContext';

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

  const groups = findCandidateGroups(profiles, {
    eligibleGroup: (candidate, final) => {
      if (placesFor(candidate.accessibilityNeeds, input.places).length === 0) return false;
      if (!final) return true;
      return !input.existingGroups.some((pastGroup) =>
        candidate.memberIds.every((memberId) => pastGroup.includes(memberId)),
      );
    },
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

// ============================================================================
// Agentic group formation
// ============================================================================

/** The model can rank an already validated cohort, but cannot choose its members. */
export const AgenticGroupDraftSchema = z.object({
  candidateIndex: z.number().int().nonnegative().describe('Index of one prevalidated cohort.'),
}).strict();
export type AgenticGroupDraft = z.infer<typeof AgenticGroupDraftSchema>;

const AGENTIC_SYSTEM_PROMPT = `You rank prevalidated Borough Buddy meetup cohorts.

You receive only aggregate candidate facts: group size, shared interest tags, shared time
blocks, rounded meeting area, compatibility scores, and accessibility needs. You do not
receive names, member IDs, addresses, individual schedules, or personal text.

Choose the candidate index with the best combination of shared interests, compatible
time, proximity, and accessibility. Return only its index. Do not create or edit a cohort,
choose members, pick a venue, or approve or publish an event.`;

async function rankGroupsWithAgent(candidates: PlannedGroup[]): Promise<number | null> {
  if (candidates.length === 0) return null;

  const agent = createDeepAgent({
    model: createPlannerModel(),
    tools: [],
    systemPrompt: AGENTIC_SYSTEM_PROMPT,
    responseFormat: toolStrategy(AgenticGroupDraftSchema),
  });

  const context = buildAgenticContext(candidates);
  const result = await agent.invoke({
    messages: [{ role: 'user', content: JSON.stringify(context) }],
  });

  const draft = (result as { structuredResponse?: unknown }).structuredResponse;
  const parsed = AgenticGroupDraftSchema.safeParse(draft);
  if (!parsed.success || parsed.data.candidateIndex >= candidates.length) return null;
  return parsed.data.candidateIndex;
}

export interface AgenticFormOptions {
  /** Minimum eligible users required. Default 15. */
  minOptedIn?: number;
  /** Let an all-demo pool skip the 15-person rule; never use for a real pilot. */
  allowDemoExemption?: boolean;
}

export interface AgenticFormedGroup {
  groupId: string;
  name: string;
  memberIds: string[];
  eventCreated: boolean;
}

/**
 * The deterministic matcher selects members. The model may rank only those eligible
 * cohorts using aggregate context, after which the existing event planner drafts a meetup.
 */
export async function formGroupsAgentic(
  prisma: PrismaClient,
  options: AgenticFormOptions = {},
): Promise<{ groups: AgenticFormedGroup[]; log: string[] }> {
  const minOptedIn = options.minOptedIn ?? MIN_OPTED_IN;

  // Read member rows in the server only; the model receives the matcher aggregates below.
  const [users, existingGroups, places] = await Promise.all([
    prisma.user.findMany({
      where: {
        onboardingCompleted: true,
        meetupInviteConsent: true,
        ageEligible22To35: true,
      },
      include: { interests: { select: { id: true } } },
    }),
    prisma.group.findMany({ select: { members: { select: { userId: true } } } }),
    prisma.place.findMany({ select: { id: true } }),
  ]);

  const plan = planNewGroups({
    users,
    existingGroups: existingGroups.map((group) => group.members.map((member) => member.userId)),
    // Place currently has no structured accessibility fields, so only residents with
    // no declared hard venue requirement can enter these server-demo cohorts.
    places: places.map((place) => ({ id: place.id, supports: [] })),
    allowDemoExemption: options.allowDemoExemption,
    minOptedIn,
  });
  const log = [...plan.log];
  if (plan.groups.length === 0) return { groups: [], log };

  let selectedIndex = 0;
  try {
    const ranked = await rankGroupsWithAgent(plan.groups);
    if (ranked !== null) selectedIndex = ranked;
    else log.push('Agent ranking unavailable; deterministic candidate selected.');
  } catch {
    log.push('Agent ranking failed; deterministic candidate selected.');
  }

  const candidate = plan.groups[selectedIndex] ?? plan.groups[0]!;
  const memberIds = candidate.memberIds;
  const name = groupName(candidate);
  const groupId = randomId('grp');
  const eventId = randomId('mtg');

  try {
    const usersById = new Map(users.map((user) => [user.id, user] as const));
    const groupForPlanning: PlanningGroup = {
      id: groupId,
      name,
      hasUnreadMessages: false,
      members: memberIds.map((userId) => {
        const user = usersById.get(userId);
        if (!user) throw new Error('cohort_member_missing');
        return { groupId, userId, user };
      }),
      meetups: [],
    };
    const draft = await planEvent(groupForPlanning, eventId);

    // Find the place
    const place = await prisma.place.findUnique({
      where: { id: draft.venueId },
      include: { interests: true },
    });
    if (!place) throw new Error('Planner chose unknown place');

    const startsAt = new Date(draft.startsAtIso);
    const endsAt = new Date(draft.endsAtIso);
    if (Number.isNaN(startsAt.getTime()) || Number.isNaN(endsAt.getTime()) || endsAt.getTime() <= startsAt.getTime()) {
      throw new Error('Planner returned invalid time range');
    }
    if (startsAt.getTime() <= Date.now()) {
      throw new Error('Planner returned time in the past');
    }

    await prisma.$transaction(async (tx) => {
      await tx.group.create({
        data: {
          id: groupId,
          name,
          members: { create: memberIds.map((userId) => ({ userId })) },
        },
      });
      await tx.meetup.create({
        data: {
          id: eventId,
          groupId,
          title: draft.title,
          activitySummary: draft.activitySummary,
          icebreakers: JSON.stringify(draft.icebreakers),
          venueId: place.id,
          startsAtIso: startsAt,
          endsAtIso: endsAt,
          status: draft.status,
          isFollowUpOffer: false,
          interests: { connect: place.interests.map(({ id }) => ({ id })) },
        },
      });
    });

    log.push(`A group of ${memberIds.length} was formed and a meetup proposal was stored.`);
    return { groups: [{ groupId, name, memberIds, eventCreated: true }], log };
  } catch {
    log.push('Event planning or persistence failed; no group or meetup was stored.');
    return { groups: [], log };
  }
}

function groupName(g: CandidateGroup): string {
  const tag = g.activityTags[0];
  if (!tag) return 'New neighbours';
  const label = tag.replace(/_/g, ' ');
  return `${label.charAt(0).toUpperCase()}${label.slice(1)} crew`;
}
