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
import type { EventRecommendation } from '../agent/recommendation';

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
  /** Build this resident's group first (see MatchOptions.seedFirst). */
  seedFirst?: string;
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
    seedFirst: input.seedFirst,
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

/**
 * What the model may return. It picks one prevalidated cohort by index and may suggest a
 * friendly name and a one-line reason. It can never choose or edit members.
 */
export const AgenticGroupDraftSchema = z.object({
  candidateIndex: z.number().int().nonnegative().describe('Index of one prevalidated cohort.'),
  name: z.string().trim().min(1).max(60).optional()
    .describe('Short friendly group name based on the shared interests. No personal details.'),
  reason: z.string().trim().min(1).max(200).optional()
    .describe('One sentence on why this cohort fits, using only the aggregate facts given.'),
}).strict();
export type AgenticGroupDraft = z.infer<typeof AgenticGroupDraftSchema>;

const AGENTIC_SYSTEM_PROMPT = `You rank prevalidated Borough Buddy meetup cohorts.

You receive only aggregate candidate facts: group size, shared interest tags, shared time
blocks, rounded meeting area, compatibility scores, and accessibility needs. You do not
receive names, member IDs, addresses, individual schedules, or personal text.

Choose the candidate index with the best combination of shared interests, compatible
time, proximity, and accessibility. Also give it a short friendly name (at most 60
characters, based on the shared interests) and a one-sentence reason (at most 200
characters) that uses only the facts given. Do not create or edit a cohort, choose
members, pick a venue, or approve or publish an event.`;

/** Asks the model to choose. Returns its raw structured answer; the server validates it. */
export type CohortRanker = (context: ReturnType<typeof buildAgenticContext>) => Promise<unknown>;

const modelRanker: CohortRanker = async (context) => {
  const agent = createDeepAgent({
    model: createPlannerModel(),
    tools: [],
    systemPrompt: AGENTIC_SYSTEM_PROMPT,
    responseFormat: toolStrategy(AgenticGroupDraftSchema),
  });
  const result = await agent.invoke({
    messages: [{ role: 'user', content: JSON.stringify(context) }],
  });
  return (result as { structuredResponse?: unknown }).structuredResponse;
};

/** Keep model-written names plain: letters, digits, spaces and light punctuation only. */
const SAFE_TEXT = /^[\p{L}\p{N} '&,.!?:()-]+$/u;

export interface CohortChoice {
  candidate: PlannedGroup;
  name: string;
  reason: string | null;
  chosenBy: 'agent' | 'matcher';
}

/**
 * Pick one of the matcher's rule-passing cohorts. The ranker sees only aggregate facts.
 * Any failure, timeout, bad index or unsafe text falls back to the matcher's choice
 * (its best-scoring cohort and a name built from shared interests).
 */
export async function chooseCohort(
  candidates: PlannedGroup[],
  log: string[],
  rank: CohortRanker = modelRanker,
  now = new Date(),
): Promise<CohortChoice | null> {
  const fallback = candidates[0];
  if (!fallback) return null;
  const matcherChoice: CohortChoice = {
    candidate: fallback,
    name: groupName(fallback),
    reason: null,
    chosenBy: 'matcher',
  };

  let raw: unknown;
  try {
    raw = await rank(buildAgenticContext(candidates, now));
  } catch {
    log.push('Agent ranking failed; matcher choice used.');
    return matcherChoice;
  }
  const parsed = AgenticGroupDraftSchema.safeParse(raw);
  const candidate = parsed.success ? candidates[parsed.data.candidateIndex] : undefined;
  if (!parsed.success || !candidate) {
    log.push('Agent ranking was invalid; matcher choice used.');
    return matcherChoice;
  }
  const name = parsed.data.name && SAFE_TEXT.test(parsed.data.name) ? parsed.data.name : groupName(candidate);
  const reason = parsed.data.reason && SAFE_TEXT.test(parsed.data.reason) ? parsed.data.reason : null;
  return { candidate, name, reason, chosenBy: 'agent' };
}

export interface AgenticFormOptions {
  /** Minimum eligible users required. Default 15. */
  minOptedIn?: number;
  /** Let an all-demo pool skip the 15-person rule; never use for a real pilot. */
  allowDemoExemption?: boolean;
  /** Swap the model ranker (tests, or a different model). */
  rank?: CohortRanker;
  /** Swap the event planner (tests). Defaults to the agent planner. */
  plan?: (group: PlanningGroup, eventId: string) => Promise<EventRecommendation>;
  /**
   * Optional deterministic planner used when the agent planner fails or is not configured
   * (e.g. planEventByRules). Its draft goes through the same checks before it is saved.
   */
  fallbackPlan?: (group: PlanningGroup, eventId: string) => Promise<EventRecommendation>;
  /**
   * When a resident asks for a group, the matcher builds their group first, and only
   * cohorts that include them are offered to the agent. Membership still comes from the
   * matcher's hard rules and scores.
   */
  forMemberId?: string;
}

export interface AgenticFormedGroup {
  groupId: string;
  name: string;
  /** One sentence from the agent on why the group fits, or null when the matcher chose. */
  reason: string | null;
  chosenBy: 'agent' | 'matcher';
  memberIds: string[];
  eventCreated: boolean;
  /** Who drafted the stored meetup, or null when no meetup was stored. */
  plannedBy: 'agent' | 'rules' | null;
  /** The stored meetup's id, or null. */
  meetupId: string | null;
}

/**
 * The deterministic matcher selects members and enforces every hard rule. The model may
 * only choose between, name and explain those cohorts using aggregate context; then the
 * existing event planner drafts a meetup. If either model fails, the matcher's group is
 * still saved (without a meetup) so the event can be planned again later.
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
      include: { interests: true },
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
    seedFirst: options.forMemberId,
  });
  const log = [...plan.log];

  let cohorts = plan.groups;
  if (options.forMemberId) {
    cohorts = plan.groups.filter((group) => group.memberIds.includes(options.forMemberId!));
    if (cohorts.length === 0) {
      log.push('No rule-passing cohort includes the requesting resident; nothing was stored.');
      return { groups: [], log };
    }
  }
  const choice = await chooseCohort(cohorts, log, options.rank);
  if (!choice) return { groups: [], log };

  // Re-check the chosen members against the loaded rows before writing anything.
  const usersById = new Map(users.map((user) => [user.id, user] as const));
  const memberIds = choice.candidate.memberIds;
  if (memberIds.some((id) => !usersById.has(id))) {
    log.push('A chosen member is no longer eligible; nothing was stored.');
    return { groups: [], log };
  }

  const { name, reason, chosenBy } = choice;
  const groupId = randomId('grp');
  const eventId = randomId('mtg');

  const groupForPlanning: PlanningGroup = {
    id: groupId,
    name,
    hasUnreadMessages: false,
    members: memberIds.map((userId) => ({ groupId, userId, user: usersById.get(userId)! })),
    meetups: [],
  };
  let meetupData: Parameters<PrismaClient['meetup']['create']>[0]['data'] | null = null;
  let plannedBy: 'agent' | 'rules' | null = null;
  const planners: ['agent' | 'rules', (g: PlanningGroup, id: string) => Promise<EventRecommendation>][] = [
    ['agent', options.plan ?? planEvent],
  ];
  if (options.fallbackPlan) planners.push(['rules', options.fallbackPlan]);

  for (const [planner, plan] of planners) {
    try {
      const draft = await plan(groupForPlanning, eventId);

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
      meetupData = {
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
      };
      plannedBy = planner;
      break;
    } catch {
      log.push(
        planner === 'agent' && options.fallbackPlan
          ? 'Agent event planning failed; trying the rule-based planner.'
          : 'Event planning failed; the group is saved without a meetup.',
      );
    }
  }

  await prisma.$transaction(async (tx) => {
    await tx.group.create({
      data: {
        id: groupId,
        name,
        members: { create: memberIds.map((userId) => ({ userId })) },
      },
    });
    if (meetupData) await tx.meetup.create({ data: meetupData });
  });

  log.push(
    meetupData
      ? `A group of ${memberIds.length} was formed and a meetup proposal was stored.`
      : `A group of ${memberIds.length} was formed; plan its meetup with /getEventRecommendations.`,
  );
  return {
    groups: [{
      groupId,
      name,
      reason,
      chosenBy,
      memberIds,
      eventCreated: meetupData !== null,
      plannedBy,
      meetupId: meetupData ? eventId : null,
    }],
    log,
  };
}

function groupName(g: CandidateGroup): string {
  const tag = g.activityTags[0];
  if (!tag) return 'New neighbours';
  const label = tag.replace(/_/g, ' ');
  return `${label.charAt(0).toUpperCase()}${label.slice(1)} crew`;
}
