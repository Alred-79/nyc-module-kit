import type { Interest, Place, Prisma, User, Venue } from '@prisma/client';

import {
  GroupSummarySchema,
  HomeFeedResponseSchema,
  MeetupProposalSchema,
  PILOT_TIMEZONE,
  PublicVenueSummarySchema,
  UserProfileSchema,
  type GroupSummary,
  type HomeFeedResponse,
  type MeetupProposal,
  type PublicVenueSummary,
  type UserProfile,
} from './contracts';
import { prisma } from './db';
import { parseJson } from './json';

// ---------- Prisma query shapes ----------

/** A user whose interests join rows have been loaded. */
export type UserWithInterests = User & { interests: Interest[] };

export const meetupInclude = {
  place: true,
  group: { include: { members: true } },
  rsvps: true,
} satisfies Prisma.MeetupInclude;

export type MeetupWithRelations = Prisma.MeetupGetPayload<{ include: typeof meetupInclude }>;

export const groupInclude = {
  members: { include: { user: { include: { interests: true } } } },
  meetups: { include: { rsvps: true } },
} satisfies Prisma.GroupInclude;

export type GroupWithRelations = Prisma.GroupGetPayload<{ include: typeof groupInclude }>;

// ---------- Projections: private records -> public contract shapes ----------

export function projectProfile(user: UserWithInterests): UserProfile {
  return UserProfileSchema.parse({
    id: user.id,
    firstName: user.firstName,
    ageEligible22To35: user.ageEligible22To35,
    area: user.area,
    interests: user.interests.map((interest) => interest.id),
    availability: parseJson<UserProfile['availability']>(user.availability, []),
    preferredGroupSize: user.preferredGroupSize,
    maxWalkMinutes: user.maxWalkMinutes,
    indoorOutdoor: user.indoorOutdoor,
    meetupInviteConsent: user.meetupInviteConsent,
    notificationsEnabled: user.notificationsEnabled,
    onboardingCompleted: user.onboardingCompleted,
    currentHobbies: user.currentHobbies,
    dreamActivity: user.dreamActivity,
    idealCompanions: user.idealCompanions,
    additionalContext: user.additionalContext,
  });
}

export function projectPlace(place: Place): PublicVenueSummary {
  return PublicVenueSummarySchema.parse({
    id: place.id,
    name: place.name,
    type: place.type,
    neighborhoodLabel: place.neighborhoodLabel,
    approxWalkMinutes: place.approxWalkMinutes,
    isIndoor: place.isIndoor,
    ...(place.accessibilityNote ? { accessibilityNote: place.accessibilityNote } : {}),
  });
}

/** Legacy projection for rows that still reference the old Venue table. */
export function projectVenue(venue: Venue): PublicVenueSummary {
  return PublicVenueSummarySchema.parse({
    id: venue.id,
    name: venue.name,
    type: venue.type,
    neighborhoodLabel: venue.neighborhoodLabel,
    approxWalkMinutes: venue.approxWalkMinutes,
    isIndoor: venue.isIndoor,
    ...(venue.accessibilityNote ? { accessibilityNote: venue.accessibilityNote } : {}),
  });
}

export function isActive(
  meetup: { status: string; startsAtIso: Date },
  now: number,
): boolean {
  return (
    (meetup.status === 'proposed' || meetup.status === 'confirmed') &&
    meetup.startsAtIso.getTime() > now
  );
}

export function projectMeetup(meetup: MeetupWithRelations, viewerId: string): MeetupProposal {
  const confirmedCount = meetup.rsvps.filter((rsvp) => rsvp.status === 'accepted').length;
  const userRsvpStatus =
    meetup.rsvps.find((rsvp) => rsvp.userId === viewerId)?.status ?? 'pending';

  return MeetupProposalSchema.parse({
    id: meetup.id,
    groupId: meetup.groupId,
    title: meetup.title,
    activitySummary: meetup.activitySummary,
    icebreakers: parseJson<string[]>(meetup.icebreakers, []),
    venue: projectPlace(meetup.place),
    startsAtIso: meetup.startsAtIso.toISOString(),
    endsAtIso: meetup.endsAtIso.toISOString(),
    timezone: PILOT_TIMEZONE,
    confirmedCount,
    groupSizeTarget: meetup.group.members.length,
    userRsvpStatus,
    status: meetup.status,
    isFollowUpOffer: meetup.isFollowUpOffer,
  });
}

export function projectGroup(group: GroupWithRelations, viewer: UserWithInterests): GroupSummary {
  const viewerInterests = new Set(viewer.interests.map((interest) => interest.id));

  const interestCounts = new Map<string, number>();
  for (const member of group.members) {
    for (const interest of member.user.interests) {
      interestCounts.set(interest.id, (interestCounts.get(interest.id) ?? 0) + 1);
    }
  }
  const sharedInterests = [...interestCounts.entries()]
    .filter(([, count]) => count >= 2)
    .map(([interest]) => interest);

  const now = Date.now();
  const nextMeetup = group.meetups
    .filter((meetup) => isActive(meetup, now))
    .sort((a, b) => a.startsAtIso.getTime() - b.startsAtIso.getTime())[0];

  return GroupSummarySchema.parse({
    id: group.id,
    name: group.name,
    members: group.members.map((member) => ({
      id: member.userId,
      firstName: member.user.firstName || 'Neighbor',
      sharedInterests: member.user.interests
        .map((interest) => interest.id)
        .filter((interest) => viewerInterests.has(interest)),
    })),
    sharedInterests,
    meetupsCompletedCount: group.meetups.filter((meetup) => meetup.status === 'completed').length,
    ...(nextMeetup ? { nextMeetupId: nextMeetup.id } : {}),
    hasUnreadMessages: group.hasUnreadMessages,
  });
}

export async function buildHomeFeed(user: UserWithInterests): Promise<HomeFeedResponse> {
  const empty: HomeFeedResponse = {
    matchPoolStatus: 'not_enough_nearby',
    pendingInvitations: [],
    upcomingMeetups: [],
    followUpSuggestions: [],
  };

  // Nobody sees groups or invitations without finishing onboarding and opting in.
  if (!user.onboardingCompleted || !user.meetupInviteConsent) return empty;

  const groups = await prisma.group.findMany({
    where: { members: { some: { userId: user.id } } },
    include: groupInclude,
  });
  if (groups.length === 0) return empty;

  const meetups = await prisma.meetup.findMany({
    where: { groupId: { in: groups.map((group) => group.id) } },
    include: meetupInclude,
    orderBy: { startsAtIso: 'asc' },
  });

  const now = Date.now();
  const active = meetups
    .filter((meetup) => isActive(meetup, now))
    .map((meetup) => projectMeetup(meetup, user.id));

  return HomeFeedResponseSchema.parse({
    matchPoolStatus: 'ready',
    pendingInvitations: active.filter(
      (meetup) => !meetup.isFollowUpOffer && meetup.userRsvpStatus === 'pending',
    ),
    upcomingMeetups: active.filter((meetup) => meetup.userRsvpStatus === 'accepted'),
    followUpSuggestions: active.filter(
      (meetup) => meetup.isFollowUpOffer && meetup.userRsvpStatus === 'pending',
    ),
  });
}
