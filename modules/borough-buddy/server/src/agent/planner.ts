import type { Group, GroupMember, Interest, Meetup, User } from '@prisma/client';
import { createDeepAgent } from 'deepagents';
import { toolStrategy } from 'langchain';

import type { AvailabilitySlot } from '../contracts';
import { parseJson } from '../json';
import { createPlannerModel } from './model';
import { EventRecommendationSchema, type EventRecommendation } from './recommendation';
import { agentTools } from './tools';

type PlanningMember = GroupMember & { user: User & { interests: Interest[] } };

export type PlanningGroup = Group & {
  members: PlanningMember[];
  meetups: Pick<Meetup, 'id' | 'title' | 'status' | 'startsAtIso'>[];
};

const SYSTEM_PROMPT = `You are Borough Buddy's event planner for an existing neighborhood group in New York City.

You receive JSON describing the group, its members, their interest IDs, their availability, and meetups the group already has.

Your job:
1. Call the searchPlaces tool with one or more interest IDs to find candidate locations. You may search several interests.
2. Choose the place that best fits the group's shared interests and practical constraints.
3. Design one small-group event and return it through the required structured output.

Rules:
- venueId must be an id returned by searchPlaces. Never invent a place id.
- Prefer interests that multiple members share.
- Search using interest IDs from the context (for example "coffee_walks"), never display names.
- Schedule a future time in America/New_York. Use ISO 8601 with an explicit offset, for example "2026-12-13T10:00:00-05:00".
- Prefer a day and time block when members are available. If no shared slot exists, choose a sensible weekend time.
- Keep the event between 60 and 120 minutes.
- Provide a short, specific title, a 1-3 sentence activitySummary, and 1-5 icebreakers.
- status must be "proposed" and isFollowUpOffer must be true.
- id must equal the provided eventId and groupId must equal the provided group id exactly.
- Do not use filesystem tools; only use searchPlaces.`;

function memberAvailability(member: PlanningMember): AvailabilitySlot[] {
  return parseJson<AvailabilitySlot[]>(member.user.availability, []);
}

function sharedAvailability(members: PlanningMember[]): AvailabilitySlot[] {
  if (members.length === 0) return [];
  const [first, ...rest] = members;
  return memberAvailability(first).filter((slot) =>
    rest.every((member) =>
      memberAvailability(member).some((other) => other.day === slot.day && other.block === slot.block),
    ),
  );
}

function sharedInterests(members: PlanningMember[]): string[] {
  const counts = new Map<string, number>();
  for (const member of members) {
    for (const interest of member.user.interests) {
      counts.set(interest.id, (counts.get(interest.id) ?? 0) + 1);
    }
  }
  return [...counts.entries()]
    .filter(([, count]) => count >= 2)
    .sort((a, b) => b[1] - a[1])
    .map(([id]) => id);
}

function buildContext(group: PlanningGroup, eventId: string) {
  return {
    eventId,
    group: { id: group.id, name: group.name, memberCount: group.members.length },
    sharedInterests: sharedInterests(group.members),
    sharedAvailability: sharedAvailability(group.members),
    members: group.members.map((member) => ({
      firstName: member.user.firstName || 'Neighbor',
      area: member.user.area,
      interests: member.user.interests.map((interest) => interest.id),
      availability: memberAvailability(member),
      preferredGroupSize: member.user.preferredGroupSize,
      maxWalkMinutes: member.user.maxWalkMinutes,
      indoorOutdoor: member.user.indoorOutdoor,
    })),
    existingMeetups: group.meetups.map((meetup) => ({
      title: meetup.title,
      status: meetup.status,
      startsAtIso: meetup.startsAtIso.toISOString(),
    })),
    nowIso: new Date().toISOString(),
    timezone: 'America/New_York',
  };
}

export async function planEvent(group: PlanningGroup, eventId: string): Promise<EventRecommendation> {
  const agent = createDeepAgent({
    model: createPlannerModel(),
    tools: agentTools,
    systemPrompt: SYSTEM_PROMPT,
    responseFormat: toolStrategy(EventRecommendationSchema),
  });

  const result = await agent.invoke({
    messages: [{ role: 'user', content: JSON.stringify(buildContext(group, eventId)) }],
  });

  const draft = (result as { structuredResponse?: EventRecommendation }).structuredResponse;
  if (!draft) throw new Error('The planner did not return a structured recommendation');
  return draft;
}
