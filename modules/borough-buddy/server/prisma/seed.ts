import 'dotenv/config';

import { PrismaClient } from '@prisma/client';

import type {
  AvailabilitySlot,
  GroupSize,
  IndoorOutdoorPref,
  InterestTag,
  NeighborhoodArea,
  VenueType,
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
  currentHobbies: string;
  dreamActivity: string;
  idealCompanions: string;
  additionalContext: string;
}

const PERSONAS: PersonaSeed[] = [
  {
    key: 'maya',
    firstName: 'Maya',
    tagline: 'Early riser · coffee walks & photography',
    area: 'downtown',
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
    currentHobbies: 'Film photography, neighborhood coffee walks, and browsing used bookstores.',
    dreamActivity: 'I’d love to try a sunrise birdwatching walk along the Raritan.',
    idealCompanions: 'Curious, low-key people who like wandering and taking photos.',
    additionalContext: 'I’m usually up early and prefer small groups.',
  },
  {
    key: 'devon',
    firstName: 'Devon',
    tagline: 'Runner · live music fan',
    area: 'buccleuch',
    interests: ['coffee_walks', 'running_walking', 'live_music'],
    availability: [
      { day: 'sat', block: 'morning' },
      { day: 'sun', block: 'morning' },
      { day: 'thu', block: 'evening' },
    ],
    preferredGroupSize: 6,
    maxWalkMinutes: 10,
    indoorOutdoor: 'either',
    currentHobbies: 'Running along the Raritan, catching live music, and trying new coffee spots.',
    dreamActivity: 'Go to a small jazz club and stay for the late set.',
    idealCompanions: 'People who are up for spontaneous plans and don’t mind walking.',
    additionalContext: 'I’m training for a half marathon, so weekend mornings are my sweet spot.',
  },
  {
    key: 'priya',
    firstName: 'Priya',
    tagline: 'Bookworm · gallery hopper',
    area: 'college_avenue',
    interests: ['books_reading', 'coffee_walks', 'art_museums'],
    availability: [
      { day: 'sun', block: 'morning' },
      { day: 'sat', block: 'afternoon' },
      { day: 'tue', block: 'evening' },
    ],
    preferredGroupSize: 4,
    maxWalkMinutes: 10,
    indoorOutdoor: 'either',
    currentHobbies: 'Reading fiction, visiting galleries, and keeping a list of every good bakery nearby.',
    dreamActivity: 'Take a pottery class or try screen printing.',
    idealCompanions: 'Thoughtful people who like a mix of quiet activities and good conversation.',
    additionalContext: 'I’m happiest in a small group with one clear plan.',
  },
  {
    key: 'lucas',
    firstName: 'Lucas',
    tagline: 'Board games · trivia nights',
    area: 'riverfront',
    interests: ['board_games', 'photography', 'trivia_puzzles', 'parks_gardens'],
    availability: [
      { day: 'sun', block: 'morning' },
      { day: 'fri', block: 'evening' },
      { day: 'sat', block: 'afternoon' },
    ],
    preferredGroupSize: 5,
    maxWalkMinutes: 15,
    indoorOutdoor: 'indoor',
    currentHobbies: 'Board games, trivia, photography, and pickup soccer in the park.',
    dreamActivity: 'Organize a neighborhood scavenger hunt.',
    idealCompanions: 'Competitive-but-friendly people who laugh when they lose.',
    additionalContext: 'I’m the person who brings the extra deck of cards.',
  },
  {
    key: 'hannah',
    firstName: 'Hannah',
    tagline: 'Gardener · home cook',
    area: 'buccleuch',
    interests: ['photography', 'parks_gardens', 'food_cooking', 'coffee_walks'],
    availability: [
      { day: 'sun', block: 'morning' },
      { day: 'wed', block: 'evening' },
      { day: 'sat', block: 'afternoon' },
    ],
    preferredGroupSize: 5,
    maxWalkMinutes: 20,
    indoorOutdoor: 'outdoor',
    currentHobbies: 'Gardening, cooking for friends, and long walks with a camera.',
    dreamActivity: 'Learn to make fresh pasta from scratch.',
    idealCompanions: 'Warm, curious people who enjoy sharing food and stories.',
    additionalContext: 'I know a lot about local community gardens.',
  },
  {
    key: 'kenji',
    firstName: 'Kenji',
    tagline: 'Film photographer · indie movies',
    area: 'feaster_park',
    interests: ['photography', 'board_games', 'film_cinema', 'live_music'],
    availability: [
      { day: 'wed', block: 'evening' },
      { day: 'fri', block: 'evening' },
      { day: 'sat', block: 'afternoon' },
    ],
    preferredGroupSize: 4,
    maxWalkMinutes: 15,
    indoorOutdoor: 'either',
    currentHobbies: 'Film photography, indie movies, board games, and record shopping.',
    dreamActivity: 'Shoot a short film with neighbors.',
    idealCompanions: 'Creative people who like odd little adventures.',
    additionalContext: 'I’m usually free on weekday evenings.',
  },
];

const VENUES = [
  {
    id: 'ven_kossuth_park',
    name: 'Kossuth Park',
    type: 'park',
    neighborhoodLabel: 'Fifth Ward',
    approxWalkMinutes: 6,
    isIndoor: false,
  },
  {
    id: 'ven_buccleuch_park',
    name: 'Buccleuch Park',
    type: 'park',
    neighborhoodLabel: 'Near Buccleuch Park',
    approxWalkMinutes: 12,
    isIndoor: false,
  },
  {
    id: 'ven_liberty_square_park',
    name: 'Liberty Square Park',
    type: 'park',
    neighborhoodLabel: 'Downtown',
    approxWalkMinutes: 7,
    isIndoor: false,
  },
  {
    id: 'ven_pittman_park',
    name: 'Pittman Park',
    type: 'park',
    neighborhoodLabel: 'Near Feaster Park',
    approxWalkMinutes: 9,
    isIndoor: false,
  },
  {
    id: 'ven_boyd_park',
    name: 'Elmer B. Boyd Park',
    type: 'park',
    neighborhoodLabel: 'Raritan riverfront',
    approxWalkMinutes: 10,
    isIndoor: false,
    accessibilityNote: 'Paved riverfront path',
  },
  {
    id: 'ven_feaster_park',
    name: 'Feaster Park',
    type: 'community_garden',
    neighborhoodLabel: 'Near Feaster Park',
    approxWalkMinutes: 9,
    isIndoor: false,
    accessibilityNote: 'Community garden inside a city park',
  },
  {
    id: 'ven_zimmerli',
    name: 'Zimmerli Art Museum',
    type: 'public_space',
    neighborhoodLabel: 'College Avenue',
    approxWalkMinutes: 8,
    isIndoor: true,
    accessibilityNote: 'Step-free access confirmed by curator review',
  },
  {
    id: 'ven_nb_library',
    name: 'New Brunswick Free Public Library',
    type: 'library',
    neighborhoodLabel: 'Downtown',
    approxWalkMinutes: 5,
    isIndoor: true,
    accessibilityNote: 'Step-free access confirmed by curator review',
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

// Candidate locations for the event-planning agent, tagged across every Interest.
const PLACES: {
  id: string;
  name: string;
  address: string;
  description: string;
  interests: InterestTag[];
}[] = [
  {
    id: 'place_buccleuch_park',
    name: 'Buccleuch Park',
    address: 'Buccleuch Park, Easton Ave, New Brunswick, NJ',
    description: 'Big park by the Raritan River with fields and trails.',
    interests: ['parks_gardens', 'running_walking', 'photography'],
  },
  {
    id: 'place_boyd_park',
    name: 'Elmer B. Boyd Park',
    address: 'Boyd Park, Raritan riverfront, New Brunswick, NJ',
    description: 'Riverfront park with an amphitheater and the paved Raritan path.',
    interests: ['running_walking', 'photography', 'live_music', 'coffee_walks', 'parks_gardens'],
  },
  {
    id: 'place_feaster_park',
    name: 'Feaster Park',
    address: 'Feaster Park, Handy St, New Brunswick, NJ',
    description: 'Neighbourhood park with courts and a community garden.',
    interests: ['parks_gardens', 'food_cooking', 'running_walking'],
  },
  {
    id: 'place_pittman_park',
    name: 'Pittman Park',
    address: 'Pittman Park, Handy St, New Brunswick, NJ',
    description: 'Small park next to Feaster Park, across Handy St.',
    interests: ['running_walking', 'parks_gardens'],
  },
  {
    id: 'place_kossuth_park',
    name: 'Kossuth Park',
    address: 'Kossuth Park, Fifth Ward, New Brunswick, NJ',
    description: 'Small Fifth Ward park with benches, good for coffee and a book.',
    interests: ['coffee_walks', 'books_reading', 'board_games', 'parks_gardens'],
  },
  {
    id: 'place_liberty_square_park',
    name: 'Liberty Square Park',
    address: 'Liberty Square Park, downtown New Brunswick, NJ',
    description: 'Downtown pocket park with a dog run, opened in 2025.',
    interests: ['coffee_walks', 'photography', 'parks_gardens'],
  },
  {
    id: 'place_nb_library',
    name: 'New Brunswick Free Public Library',
    address: '60 Livingston Ave, New Brunswick, NJ 08901',
    description: 'Free public library on Livingston Ave. Closed Sundays and Friday and Saturday evenings.',
    interests: ['books_reading', 'board_games', 'trivia_puzzles', 'film_cinema', 'crafts_diy'],
  },
  {
    id: 'place_zimmerli',
    name: 'Zimmerli Art Museum',
    address: '71 Hamilton St, New Brunswick, NJ 08901',
    description: 'Free-admission art museum on Voorhees Mall. Afternoons only, closed Mondays and Tuesdays.',
    interests: ['art_museums', 'photography'],
  },
];

// Display metadata for the API's venue summary (PublicVenueSummary). Kept separate from
// the place descriptions above so the Place table can also be used by the agent.
interface PlaceMeta {
  type: VenueType;
  neighborhoodLabel: string;
  approxWalkMinutes: number;
  isIndoor: boolean;
  accessibilityNote?: string;
}

const PLACE_META: Record<string, PlaceMeta> = {
  place_buccleuch_park: {
    type: 'park',
    neighborhoodLabel: 'Near Buccleuch Park',
    approxWalkMinutes: 12,
    isIndoor: false,
  },
  place_boyd_park: {
    type: 'park',
    neighborhoodLabel: 'Raritan riverfront',
    approxWalkMinutes: 10,
    isIndoor: false,
    accessibilityNote: 'Paved riverfront path',
  },
  place_feaster_park: {
    type: 'community_garden',
    neighborhoodLabel: 'Near Feaster Park',
    approxWalkMinutes: 9,
    isIndoor: false,
    accessibilityNote: 'Community garden inside a city park',
  },
  place_pittman_park: {
    type: 'park',
    neighborhoodLabel: 'Near Feaster Park',
    approxWalkMinutes: 9,
    isIndoor: false,
  },
  place_kossuth_park: {
    type: 'park',
    neighborhoodLabel: 'Fifth Ward',
    approxWalkMinutes: 6,
    isIndoor: false,
  },
  place_liberty_square_park: {
    type: 'park',
    neighborhoodLabel: 'Downtown',
    approxWalkMinutes: 7,
    isIndoor: false,
  },
  place_nb_library: {
    type: 'library',
    neighborhoodLabel: 'Downtown',
    approxWalkMinutes: 5,
    isIndoor: true,
    accessibilityNote: 'Step-free access confirmed by curator review',
  },
  place_zimmerli: {
    type: 'public_space',
    neighborhoodLabel: 'College Avenue',
    approxWalkMinutes: 8,
    isIndoor: true,
    accessibilityNote: 'Step-free access confirmed by curator review',
  },
};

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
    prisma.place.deleteMany(),
    prisma.interest.deleteMany(),
  ]);

  for (const venue of VENUES) {
    await prisma.venue.create({ data: venue });
  }

  for (const interest of INTERESTS) {
    await prisma.interest.create({ data: interest });
  }

  for (const place of PLACES) {
    const { interests, ...rest } = place;
    const meta = PLACE_META[place.id];
    if (!meta) throw new Error(`Missing display metadata for ${place.id}`);
    await prisma.place.create({
      data: {
        ...rest,
        ...meta,
        interests: { connect: interests.map((id) => ({ id })) },
      },
    });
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
        currentHobbies: persona.currentHobbies,
        dreamActivity: persona.dreamActivity,
        idealCompanions: persona.idealCompanions,
        additionalContext: persona.additionalContext,
      },
    });
  }

  await prisma.group.create({
    data: {
      id: GROUP_IDS.tompkinsMornings,
      name: 'Sunday Morning Crew',
      hasUnreadMessages: true,
      members: {
        create: [maya, devon, priya, lucas, hannah].map((userId) => ({ userId })),
      },
    },
  });

  await prisma.group.create({
    data: {
      id: GROUP_IDS.alphabetPhoto,
      name: 'Downtown Photo Walkers',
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
      venueId: 'place_nb_library',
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
        'What was the first spot you found when you moved to New Brunswick?',
        'Best coffee within a five-minute walk?',
        'What’s one thing you want to try in the neighborhood this season?',
      ],
      interests: ['coffee_walks', 'parks_gardens'] as InterestTag[],
      venueId: 'place_kossuth_park',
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
      venueId: 'place_boyd_park',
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
      venueId: 'place_feaster_park',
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
    `Seeded ${PERSONAS.length} residents, ${VENUES.length} venues, ${PLACES.length} places, ` +
      `${INTERESTS.length} interests, 2 groups, ${meetups.length} meetups.`,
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
