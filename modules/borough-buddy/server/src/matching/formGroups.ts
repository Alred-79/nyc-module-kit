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
import { OnboardingRejected, profileFromUser, type MatchableUser, type ProfileExtras } from './onboarding';
import type { CandidateGroup, MatchProfile } from './types';
import { createPlannerModel } from '../agent/model';
import { searchPlaces } from '../agent/tools';
import { randomId } from '../ids';
import { planEvent } from '../agent/planner';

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

/** User profile with personalization fields for the agent. */
interface UserWithPersonalization {
  id: string;
  firstName: string;
  area: string | null;
  interests: { id: string }[];
  availability: string; // JSON {day, block}[]
  preferredGroupSize: number;
  maxWalkMinutes: number;
  indoorOutdoor: string;
  currentHobbies: string;
  dreamActivity: string;
  idealCompanions: string;
  additionalContext: string;
}

/** Group formation output from the agent. */
export const AgenticGroupDraftSchema = z.object({
  name: z.string().min(1).max(100).describe('Name for the new group.'),
  memberIds: z.array(z.string().min(1)).min(4).max(6).describe('User IDs for the group members (4-6).'),
  rationale: z.string().min(1).max(500).describe('Why these members were grouped together.'),
});
export type AgenticGroupDraft = z.infer<typeof AgenticGroupDraftSchema>;

const AGENTIC_SYSTEM_PROMPT = `You are Borough Buddy's group formation agent for New York City.

You receive a pool of eligible users, each with:
- First name and rough area
- Interest tags
- Available day/time blocks
- Preferred group size and max walk minutes
- Indoor/outdoor preference
- Personal context (hobbies, dream activities, ideal companions, additional notes)

Your job:
1. Analyze the pool and form ONE cohesive group of 4-6 people who would enjoy meeting each other.
2. Consider: shared interests, compatible schedules, geographic proximity, similar group size preferences, and personal context compatibility.
3. The group should feel like a natural fit - people who would actually want to hang out together.
4. Return the group through the required structured output.

Rules:
- Group must have 4-6 members.
- Prefer people with overlapping interests and availability.
- Consider personal context: hobbies, dream activities, and ideal companion descriptions should align.
- Do not put people together who have conflicting preferences (e.g., someone who only wants indoor with someone who only wants outdoor).
- Return a descriptive group name based on the common thread.
- Provide a brief rationale explaining why this group makes sense.`;

function buildAgenticContext(users: UserWithPersonalization[], now = new Date()) {
  return {
    users: users.map((u) => ({
      id: u.id,
      firstName: u.firstName,
      area: u.area,
      interests: u.interests.map((i) => i.id),
      availability: JSON.parse(u.availability),
      preferredGroupSize: u.preferredGroupSize,
      maxWalkMinutes: u.maxWalkMinutes,
      indoorOutdoor: u.indoorOutdoor,
      currentHobbies: u.currentHobbies,
      dreamActivity: u.dreamActivity,
      idealCompanions: u.idealCompanions,
      additionalContext: u.additionalContext,
    })),
    nowIso: now.toISOString(),
    timezone: 'America/New_York',
  };
}

async function formGroupWithAgent(
  prisma: PrismaClient,
  users: UserWithPersonalization[],
  existingGroupMemberSets: string[][],
): Promise<{ groupId: string; name: string; memberIds: string[] } | null> {
  if (users.length < 4) return null;

  const agent = createDeepAgent({
    model: createPlannerModel(),
    tools: [searchPlaces],
    systemPrompt: AGENTIC_SYSTEM_PROMPT,
    responseFormat: toolStrategy(AgenticGroupDraftSchema),
  });

  const context = buildAgenticContext(users);
  const result = await agent.invoke({
    messages: [{ role: 'user', content: JSON.stringify(context) }],
  });

  const draft = (result as { structuredResponse?: unknown }).structuredResponse;
  if (!draft) return null;

  const parsed = AgenticGroupDraftSchema.safeParse(draft);
  if (!parsed.success) return null;

  const { name, memberIds, rationale } = parsed.data;

  // Check for duplicate group (same exact members)
  const proposedSet = new Set(memberIds);
  for (const existingGroup of existingGroupMemberSets) {
    if (existingGroup.length === memberIds.length && existingGroup.every((id) => proposedSet.has(id))) {
      console.log(`Agentic group formation: duplicate group detected, skipping. Rationale: ${rationale}`);
      return null;
    }
  }

  // Create the group in the database
  const groupId = randomId('grp');
  await prisma.group.create({
    data: {
      id: groupId,
      name,
      members: { create: memberIds.map((userId) => ({ userId })) },
    },
  });

  console.log(`Agentic group formed: ${name} (${groupId}) with ${memberIds.length} members. Rationale: ${rationale}`);
  return { groupId, name, memberIds };
}

function getExistingGroupMemberSets(existing: { members: { userId: string }[] }[]): string[][] {
  return existing.map((g) => g.members.map((m) => m.userId));
}

export interface AgenticFormOptions {
  /** Maximum retry attempts if duplicate group is generated. Default 3. */
  maxRetries?: number;
  /** Minimum eligible users required. Default 15. */
  minOptedIn?: number;
}

export interface AgenticFormedGroup {
  groupId: string;
  name: string;
  memberIds: string[];
  eventCreated: boolean;
}

/**
 * Agentic group formation: uses a LangChain deep agent to form a personalized group
 * based on users' open-ended responses, then creates an initial event for them.
 */
export async function formGroupsAgentic(
  prisma: PrismaClient,
  options: AgenticFormOptions = {},
): Promise<{ groups: AgenticFormedGroup[]; log: string[] }> {
  const log: string[] = [];
  const maxRetries = options.maxRetries ?? 3;
  const minOptedIn = options.minOptedIn ?? MIN_OPTED_IN;

  // Load eligible users with personalization fields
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

  log.push(`Loaded ${users.length} eligible users for agentic grouping`);

  if (users.length < minOptedIn) {
    log.push(`Only ${users.length} opted in, need ${minOptedIn}. No group formed.`);
    return { groups: [], log };
  }

  // Convert to UserWithPersonalization type
  const usersWithPersonalization: UserWithPersonalization[] = users.map((u) => ({
    id: u.id,
    firstName: u.firstName,
    area: u.area,
    interests: u.interests,
    availability: u.availability,
    preferredGroupSize: u.preferredGroupSize,
    maxWalkMinutes: u.maxWalkMinutes,
    indoorOutdoor: u.indoorOutdoor,
    currentHobbies: u.currentHobbies,
    dreamActivity: u.dreamActivity,
    idealCompanions: u.idealCompanions,
    additionalContext: u.additionalContext,
  }));

  const existingGroupMemberSets = getExistingGroupMemberSets(existingGroups);

  // Try to form a group with retries for duplicates
  let formedGroup: { groupId: string; name: string; memberIds: string[] } | null = null;
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    log.push(`Agentic group formation attempt ${attempt}/${maxRetries}`);
    formedGroup = await formGroupWithAgent(prisma, usersWithPersonalization, existingGroupMemberSets);
    if (formedGroup) break;
    log.push(`Attempt ${attempt} produced duplicate or invalid group, retrying...`);
  }

  if (!formedGroup) {
    log.push(`Failed to form unique group after ${maxRetries} attempts.`);
    return { groups: [], log };
  }

  // Now create an event for this group using the existing planner
  const { groupId, name, memberIds } = formedGroup;
  let eventCreated = false;

  try {
    // Load the full group with members for planEvent
    const group = await prisma.group.findUnique({
      where: { id: groupId },
      include: {
        members: { include: { user: { include: { interests: true } } } },
        meetups: { select: { id: true, title: true, status: true, startsAtIso: true } },
      },
    });

    if (!group) {
      throw new Error('Group not found after creation');
    }

    const eventId = randomId('mtg');
    const draft = await planEvent(group as any, eventId);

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

    // Create meetup with isFollowUpOffer = false (first meeting)
    await prisma.meetup.create({
      data: {
        id: eventId,
        groupId: group.id,
        title: draft.title,
        activitySummary: draft.activitySummary,
        icebreakers: JSON.stringify(draft.icebreakers),
        venueId: place.id,
        startsAtIso: startsAt,
        endsAtIso: endsAt,
        status: draft.status,
        isFollowUpOffer: false, // This is the first meeting
        interests: { connect: place.interests.map(({ id }) => ({ id })) },
      },
    });

    eventCreated = true;
    log.push(`Event created for group ${name} (${groupId}): ${draft.title}`);
  } catch (error) {
    console.error('Agentic event creation failed:', error);
    log.push(`Event creation failed for group ${name}: ${error instanceof Error ? error.message : 'Unknown error'}`);
  }

  return { groups: [{ groupId, name, memberIds, eventCreated }], log };
}

function groupName(g: CandidateGroup): string {
  const tag = g.activityTags[0];
  if (!tag) return 'New neighbours';
  const label = tag.replace(/_/g, ' ');
  return `${label.charAt(0).toUpperCase()}${label.slice(1)} crew`;
}
