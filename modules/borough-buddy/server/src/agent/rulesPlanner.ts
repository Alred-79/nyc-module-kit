import { prisma } from '../db';
import { nextWeekdayDateKey, pilotDateKey, pilotLocalToUtcIso } from '../dates';
import { buildPlannerContext, type PlanningGroup } from './planner';
import { EventRecommendationSchema, type EventRecommendation } from './recommendation';

/**
 * Deterministic event plan used when the agent planner is not configured or fails.
 * Same inputs as the agent (shared interests and shared day-parts only), same output
 * shape, and the caller runs the same checks (known place, future time) before saving.
 */

const WEEKDAY: Record<string, number> = { sun: 0, mon: 1, tue: 2, wed: 3, thu: 4, fri: 5, sat: 6 };
const BLOCK_START: Record<string, string> = { morning: '10:00', afternoon: '14:00', evening: '18:30' };
const DURATION_MINUTES = 90;

export type PlaceFinder = (interest: string) => Promise<{ id: string; name: string }[]>;
export type InterestNamer = (interest: string) => Promise<string | null>;

const findPlacesInDb: PlaceFinder = (interest) =>
  prisma.place.findMany({
    where: { interests: { some: { id: interest } } },
    select: { id: true, name: true },
    // Closest public place first.
    orderBy: [{ approxWalkMinutes: 'asc' }, { name: 'asc' }],
  });

const nameInterestInDb: InterestNamer = async (interest) =>
  (await prisma.interest.findUnique({ where: { id: interest }, select: { name: true } }))?.name ?? null;

export async function planEventByRules(
  group: Pick<PlanningGroup, 'id' | 'members'>,
  eventId: string,
  findPlaces: PlaceFinder = findPlacesInDb,
  nameInterest: InterestNamer = nameInterestInDb,
  now = new Date(),
): Promise<EventRecommendation> {
  const context = buildPlannerContext(group, now);
  const [slot] = context.sharedAvailability;
  if (!slot) throw new Error('no_shared_time');

  // The most widely shared interest that has at least one known public place.
  let interest: string | undefined;
  let place: { id: string; name: string } | undefined;
  for (const candidate of context.sharedInterests) {
    const [first] = await findPlaces(candidate);
    if (first) {
      interest = candidate;
      place = first;
      break;
    }
  }
  if (!interest || !place) throw new Error('no_place_for_shared_interests');

  // Next occurrence of the shared day-part, at least one day ahead, in New York time.
  const day = nextWeekdayDateKey(pilotDateKey(now), WEEKDAY[slot.day]!, 1);
  const startsAtIso = pilotLocalToUtcIso(day, BLOCK_START[slot.block]!);
  const endsAtIso = new Date(Date.parse(startsAtIso) + DURATION_MINUTES * 60_000).toISOString();
  const name = (await nameInterest(interest)) ?? interest.replace(/_/g, ' ');
  const label = name.toLowerCase();

  return EventRecommendationSchema.parse({
    id: eventId,
    groupId: group.id,
    title: `${name.charAt(0).toUpperCase()}${name.slice(1)} at ${place.name}`.slice(0, 120),
    activitySummary: `A relaxed ${DURATION_MINUTES}-minute meetup for neighbours who share an interest in ${label}.`,
    icebreakers: [`What got you into ${label}?`, 'What is your favourite spot in the neighbourhood?'],
    venueId: place.id,
    startsAtIso,
    endsAtIso,
    status: 'proposed',
    isFollowUpOffer: true,
  });
}
