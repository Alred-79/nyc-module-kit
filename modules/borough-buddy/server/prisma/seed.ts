import 'dotenv/config';

import { PrismaClient } from '@prisma/client';

import type {
  AvailabilitySlot,
  GroupSize,
  IndoorOutdoorPref,
  InterestTag,
  NeighborhoodArea,
  WalkMinutes,
} from '../src/contracts';
import {
  addDaysToDateKey,
  nextWeekdayDateKey,
  pilotDateKey,
  pilotLocalToUtcIso,
} from '../src/dates';

const prisma = new PrismaClient();

// Demo data mirrors modules/borough-buddy/mobile/src/api/mockData.ts.
// Venues are real public places; residents are made up; no coordinates are stored.

interface PersonaSeed {
  key: string;
  firstName: string;
  tagline: string;
  area: NeighborhoodArea;
  interests: InterestTag[];
  availability: AvailabilitySlot[];
  preferredGroupSize: GroupSize;
  maxWalkMinutes: WalkMinutes;
  indoorOutdoor: IndoorOutdoorPref;
}

const PERSONAS: PersonaSeed[] = [
  {
    key: 'maya',
    firstName: 'Maya',
    tagline: 'Early riser · coffee walks & photography',
    area: 'alphabet_city',
    interests: ['coffee_walks', 'photography', 'parks_gardens', 'books_reading'],
    availability: [
      { day: 'sat', block: 'morning' },
      { day: 'sun', block: 'morning' },
      { day: 'wed', block: 'evening' },
      { day: 'sat', block: 'afternoon' },
    ],
    preferredGroupSize: 5,
    maxWalkMinutes: 15,
    indoorOutdoor: 'outdoor',
  },
  {
    key: 'devon',
    firstName: 'Devon',
    tagline: 'Runner · live music fan',
    area: 'tompkins_square',
    interests: ['coffee_walks', 'running_walking', 'live_music'],
    availability: [
      { day: 'sat', block: 'morning' },
      { day: 'sun', block: 'morning' },
      { day: 'thu', block: 'evening' },
    ],
    preferredGroupSize: 6,
    maxWalkMinutes: 10,
    indoorOutdoor: 'either',
  },
  {
    key: 'priya',
    firstName: 'Priya',
    tagline: 'Bookworm · gallery hopper',
    area: 'st_marks',
    interests: ['books_reading', 'coffee_walks', 'art_museums'],
    availability: [
      { day: 'sun', block: 'morning' },
      { day: 'sat', block: 'afternoon' },
      { day: 'tue', block: 'evening' },
    ],
    preferredGroupSize: 4,
    maxWalkMinutes: 10,
    indoorOutdoor: 'either',
  },
  {
    key: 'lucas',
    firstName: 'Lucas',
    tagline: 'Board games · trivia nights',
    area: 'astor_place',
    interests: ['board_games', 'photography', 'trivia_puzzles', 'parks_gardens'],
    availability: [
      { day: 'sun', block: 'morning' },
      { day: 'fri', block: 'evening' },
      { day: 'sat', block: 'afternoon' },
    ],
    preferredGroupSize: 5,
    maxWalkMinutes: 15,
    indoorOutdoor: 'indoor',
  },
  {
    key: 'hannah',
    firstName: 'Hannah',
    tagline: 'Gardener · home cook',
    area: 'east_village_north',
    interests: ['photography', 'parks_gardens', 'food_cooking', 'coffee_walks'],
    availability: [
      { day: 'sun', block: 'morning' },
      { day: 'wed', block: 'evening' },
      { day: 'sat', block: 'afternoon' },
    ],
    preferredGroupSize: 5,
    maxWalkMinutes: 20,
    indoorOutdoor: 'outdoor',
  },
  {
    key: 'kenji',
    firstName: 'Kenji',
    tagline: 'Film photographer · indie movies',
    area: 'cooper_square',
    interests: ['photography', 'board_games', 'film_cinema', 'live_music'],
    availability: [
      { day: 'wed', block: 'evening' },
      { day: 'fri', block: 'evening' },
      { day: 'sat', block: 'afternoon' },
    ],
    preferredGroupSize: 4,
    maxWalkMinutes: 15,
    indoorOutdoor: 'either',
  },
];

const VENUES = [
  {
    id: 'ven_tompkins_square_park',
    name: 'Tompkins Square Park',
    type: 'park',
    neighborhoodLabel: 'Tompkins Square',
    approxWalkMinutes: 6,
    isIndoor: false,
    accessibilityNote: 'Paved paths throughout the park',
  },
  {
    id: 'ven_stuyvesant_square_park',
    name: 'Stuyvesant Square Park',
    type: 'park',
    neighborhoodLabel: 'Stuyvesant Square (just west of the East Village)',
    approxWalkMinutes: 14,
    isIndoor: false,
  },
  {
    id: 'ven_astor_place_plaza',
    name: 'Astor Place Plaza',
    type: 'plaza',
    neighborhoodLabel: 'Astor Place',
    approxWalkMinutes: 8,
    isIndoor: false,
  },
  {
    id: 'ven_cooper_triangle',
    name: 'Cooper Triangle',
    type: 'plaza',
    neighborhoodLabel: 'Cooper Square',
    approxWalkMinutes: 9,
    isIndoor: false,
  },
  {
    id: 'ven_51_astor_place',
    name: '51 Astor Place Plaza',
    type: 'pops',
    neighborhoodLabel: 'Astor Place',
    approxWalkMinutes: 8,
    isIndoor: false,
  },
  {
    id: 'ven_6bc_botanical_garden',
    name: '6BC Botanical Garden',
    type: 'community_garden',
    neighborhoodLabel: 'Alphabet City',
    approxWalkMinutes: 10,
    isIndoor: false,
    accessibilityNote: 'Open to the public during posted garden hours',
  },
  {
    id: 'ven_la_plaza_cultural',
    name: 'La Plaza Cultural',
    type: 'community_garden',
    neighborhoodLabel: 'Alphabet City',
    approxWalkMinutes: 11,
    isIndoor: false,
    accessibilityNote: 'Open to the public during posted garden hours',
  },
  {
    id: 'ven_tompkins_square_library',
    name: 'NYPL Tompkins Square Library',
    type: 'library',
    neighborhoodLabel: 'Tompkins Square',
    approxWalkMinutes: 5,
    isIndoor: true,
  },
];

// Interest rows are shared by resident profiles (User) and event tags (Meetup).
const INTERESTS: { id: InterestTag; name: string }[] = [
  { id: 'coffee_walks', name: 'Coffee walks' },
  { id: 'books_reading', name: 'Books & reading' },
  { id: 'running_walking', name: 'Running & walking' },
  { id: 'board_games', name: 'Board games' },
  { id: 'photography', name: 'Photography' },
  { id: 'live_music', name: 'Live music' },
  { id: 'art_museums', name: 'Art & museums' },
  { id: 'food_cooking', name: 'Food & cooking' },
  { id: 'parks_gardens', name: 'Parks & gardens' },
  { id: 'trivia_puzzles', name: 'Trivia & puzzles' },
  { id: 'film_cinema', name: 'Film & cinema' },
  { id: 'crafts_diy', name: 'Crafts & DIY' },
];

const userIdFor = (key: string) => `usr_${key}`;

const GROUP_IDS = {
  tompkinsMornings: 'grp_tompkins_mornings',
  alphabetPhoto: 'grp_alphabet_photo',
} as const;

const MEETUP_IDS = {
  firstBookSwap: 'mtg_first_book_swap',
  coffeeWalk: 'mtg_coffee_walk',
  photoWalk: 'mtg_photo_walk',
  gardenFollowUp: 'mtg_garden_follow_up',
} as const;

async function main(): Promise<void> {
  const now = new Date();
  const today = pilotDateKey(now);
  const at = (dateKey: string, time: string) => new Date(pilotLocalToUtcIso(dateKey, time));

  const photoWalkDay = nextWeekdayDateKey(today, 6, 1); // Saturday
  const coffeeWalkDay = nextWeekdayDateKey(today, 0, 2); // Sunday
  const followUpDay = addDaysToDateKey(coffeeWalkDay, 7);
  const bookSwapDay = addDaysToDateKey(coffeeWalkDay, -14);

  const maya = userIdFor('maya');
  const devon = userIdFor('devon');
  const priya = userIdFor('priya');
  const lucas = userIdFor('lucas');
  const hannah = userIdFor('hannah');
  const kenji = userIdFor('kenji');

  await prisma.$transaction([
    prisma.safetyAction.deleteMany(),
    prisma.rsvp.deleteMany(),
    prisma.meetup.deleteMany(),
    prisma.groupMember.deleteMany(),
    prisma.group.deleteMany(),
    prisma.session.deleteMany(),
    prisma.venue.deleteMany(),
    prisma.user.deleteMany(),
    prisma.interest.deleteMany(),
  ]);

  for (const venue of VENUES) {
    await prisma.venue.create({ data: venue });
  }

  for (const interest of INTERESTS) {
    await prisma.interest.create({ data: interest });
  }

  for (const persona of PERSONAS) {
    await prisma.user.create({
      data: {
        id: userIdFor(persona.key),
        email: `${persona.key}@demo.boroughbuddy.test`,
        tagline: persona.tagline,
        isDemo: true,
        firstName: persona.firstName,
        ageEligible22To35: true,
        area: persona.area,
        interests: { connect: persona.interests.map((id) => ({ id })) },
        availability: JSON.stringify(persona.availability),
        preferredGroupSize: persona.preferredGroupSize,
        maxWalkMinutes: persona.maxWalkMinutes,
        indoorOutdoor: persona.indoorOutdoor,
        meetupInviteConsent: true,
        notificationsEnabled: true,
        onboardingCompleted: true,
      },
    });
  }

  await prisma.group.create({
    data: {
      id: GROUP_IDS.tompkinsMornings,
      name: 'Tompkins Morning Crew',
      hasUnreadMessages: true,
      members: {
        create: [maya, devon, priya, lucas, hannah].map((userId) => ({ userId })),
      },
    },
  });

  await prisma.group.create({
    data: {
      id: GROUP_IDS.alphabetPhoto,
      name: 'Alphabet City Photo Walkers',
      hasUnreadMessages: false,
      members: {
        create: [maya, kenji, hannah, lucas].map((userId) => ({ userId })),
      },
    },
  });

  const meetups = [
    {
      id: MEETUP_IDS.firstBookSwap,
      groupId: GROUP_IDS.tompkinsMornings,
      title: 'Sunday morning book swap',
      activitySummary: 'Bring a book you loved and leave with a new one.',
      icebreakers: ['What book do you recommend to everyone?'],
      interests: ['books_reading'] as InterestTag[],
      venueId: 'ven_tompkins_square_library',
      startsAtIso: at(bookSwapDay, '11:00'),
      endsAtIso: at(bookSwapDay, '12:00'),
      status: 'completed',
      isFollowUpOffer: false,
      rsvps: {
        [maya]: 'accepted',
        [devon]: 'accepted',
        [priya]: 'accepted',
        [hannah]: 'accepted',
        [lucas]: 'declined',
      } as Record<string, string>,
    },
    {
      id: MEETUP_IDS.coffeeWalk,
      groupId: GROUP_IDS.tompkinsMornings,
      title: 'Sunday morning coffee walk',
      activitySummary:
        'Grab a coffee on your way and take a slow loop around the park together.',
      icebreakers: [
        'What was the first spot you found when you moved to the East Village?',
        'Best coffee within a five-minute walk?',
        'What’s one thing you want to try in the neighborhood this season?',
      ],
      interests: ['coffee_walks', 'parks_gardens'] as InterestTag[],
      venueId: 'ven_tompkins_square_park',
      startsAtIso: at(coffeeWalkDay, '10:00'),
      endsAtIso: at(coffeeWalkDay, '11:30'),
      status: 'proposed',
      isFollowUpOffer: false,
      rsvps: {
        [devon]: 'accepted',
        [priya]: 'accepted',
        [maya]: 'pending',
        [lucas]: 'pending',
        [hannah]: 'pending',
      } as Record<string, string>,
    },
    {
      id: MEETUP_IDS.photoWalk,
      groupId: GROUP_IDS.alphabetPhoto,
      title: 'Saturday afternoon photo walk',
      activitySummary:
        'Phones or cameras welcome. We’ll wander the garden and swap our favorite shots.',
      icebreakers: [
        'What’s the best photo you’ve taken in the city?',
        'Film, phone or digital — and why?',
      ],
      interests: ['photography', 'parks_gardens'] as InterestTag[],
      venueId: 'ven_la_plaza_cultural',
      startsAtIso: at(photoWalkDay, '14:00'),
      endsAtIso: at(photoWalkDay, '15:30'),
      status: 'confirmed',
      isFollowUpOffer: false,
      rsvps: {
        [maya]: 'accepted',
        [kenji]: 'accepted',
        [hannah]: 'accepted',
        [lucas]: 'pending',
      } as Record<string, string>,
    },
    {
      id: MEETUP_IDS.gardenFollowUp,
      groupId: GROUP_IDS.tompkinsMornings,
      title: 'Round two: Sunday morning in the garden',
      activitySummary:
        'Your group clicked at the book swap. Want to meet again among the plants?',
      icebreakers: ['What’s something new you read since the book swap?'],
      interests: ['books_reading', 'parks_gardens'] as InterestTag[],
      venueId: 'ven_6bc_botanical_garden',
      startsAtIso: at(followUpDay, '11:00'),
      endsAtIso: at(followUpDay, '12:30'),
      status: 'proposed',
      isFollowUpOffer: true,
      rsvps: {} as Record<string, string>,
    },
  ];

  for (const meetup of meetups) {
    const { rsvps, icebreakers, interests, ...rest } = meetup;
    await prisma.meetup.create({
      data: {
        ...rest,
        icebreakers: JSON.stringify(icebreakers),
        interests: { connect: interests.map((id) => ({ id })) },
        rsvps: {
          create: Object.entries(rsvps).map(([userId, status]) => ({ userId, status })),
        },
      },
    });
  }

  console.info(
    `Seeded ${PERSONAS.length} residents, ${VENUES.length} venues, ${INTERESTS.length} interests, 2 groups, ${meetups.length} meetups.`,
  );
}

main()
  .catch((error) => {
    console.error('Seed failed', error);
    process.exitCode = 1;
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
