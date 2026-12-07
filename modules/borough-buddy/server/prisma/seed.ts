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
    currentHobbies: 'Film photography, neighborhood coffee walks, and browsing used bookstores.',
    dreamActivity: 'I’d love to try a sunrise birdwatching walk in the salt marshes.',
    idealCompanions: 'Curious, low-key people who like wandering and taking photos.',
    additionalContext: 'I’m usually up early and prefer small groups.',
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
    currentHobbies: 'Running along the East River, catching live music, and trying new coffee spots.',
    dreamActivity: 'Go to a small jazz club and stay for the late set.',
    idealCompanions: 'People who are up for spontaneous plans and don’t mind walking.',
    additionalContext: 'I’m training for a half marathon, so weekend mornings are my sweet spot.',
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
    currentHobbies: 'Reading fiction, visiting galleries, and keeping a list of every good bakery nearby.',
    dreamActivity: 'Take a pottery class or try screen printing.',
    idealCompanions: 'Thoughtful people who like a mix of quiet activities and good conversation.',
    additionalContext: 'I’m happiest in a small group with one clear plan.',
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
    currentHobbies: 'Board games, trivia, photography, and pickup soccer in the park.',
    dreamActivity: 'Organize a neighborhood scavenger hunt.',
    idealCompanions: 'Competitive-but-friendly people who laugh when they lose.',
    additionalContext: 'I’m the person who brings the extra deck of cards.',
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
    currentHobbies: 'Gardening, cooking for friends, and long walks with a camera.',
    dreamActivity: 'Learn to make fresh pasta from scratch.',
    idealCompanions: 'Warm, curious people who enjoy sharing food and stories.',
    additionalContext: 'I know a lot about local community gardens.',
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
    currentHobbies: 'Film photography, indie movies, board games, and record shopping.',
    dreamActivity: 'Shoot a short film with neighbors.',
    idealCompanions: 'Creative people who like odd little adventures.',
    additionalContext: 'I’m usually free on weekday evenings.',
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

// Candidate locations for the event-planning agent, tagged across every Interest.
const PLACES: {
  id: string;
  name: string;
  address: string;
  description: string;
  interests: InterestTag[];
}[] = [
  {
    id: 'place_tompkins_square_park',
    name: 'Tompkins Square Park',
    address: '500 E 9th St, New York, NY 10009',
    description: 'Leafy East Village park with open lawns, a dog run, and plenty of benches.',
    interests: ['parks_gardens', 'running_walking', 'photography'],
  },
  {
    id: 'place_east_river_esplanade',
    name: 'East River Esplanade',
    address: 'FDR Dr & E 6th St, New York, NY 10009',
    description: 'Waterfront path for running, cycling, and skyline photos.',
    interests: ['running_walking', 'photography', 'parks_gardens'],
  },
  {
    id: 'place_moma',
    name: 'Museum of Modern Art',
    address: '11 W 53rd St, New York, NY 10019',
    description: 'Modern art galleries, film screenings, and rotating exhibitions.',
    interests: ['art_museums', 'film_cinema', 'photography'],
  },
  {
    id: 'place_met_museum',
    name: 'The Metropolitan Museum of Art',
    address: '1000 5th Ave, New York, NY 10028',
    description: 'Encyclopedic art museum spanning ancient to contemporary collections.',
    interests: ['art_museums', 'books_reading'],
  },
  {
    id: 'place_tenement_museum',
    name: 'Tenement Museum',
    address: '103 Orchard St, New York, NY 10002',
    description: 'Immersive tours of immigrant life in a historic Lower East Side building.',
    interests: ['art_museums', 'books_reading'],
  },
  {
    id: 'place_nypl_tompkins',
    name: 'NYPL Tompkins Square Library',
    address: '331 E 10th St, New York, NY 10009',
    description: 'Neighborhood library with reading rooms and free community programs.',
    interests: ['books_reading', 'coffee_walks'],
  },
  {
    id: 'place_word_bookstore',
    name: 'Word Bookstore',
    address: '123 E 7th St, New York, NY 10009',
    description: 'Independent bookstore with author events and a cozy reading corner.',
    interests: ['books_reading', 'coffee_walks'],
  },
  {
    id: 'place_ninth_street_espresso',
    name: 'Ninth Street Espresso',
    address: '341 E 10th St, New York, NY 10009',
    description: 'Minimalist coffee bar known for careful espresso and pour-overs.',
    interests: ['coffee_walks', 'books_reading'],
  },
  {
    id: 'place_variety_roasters',
    name: 'Variety Coffee Roasters',
    address: '121 E 7th St, New York, NY 10009',
    description: 'Roastery cafe with single-origin beans and bright window seating.',
    interests: ['coffee_walks', 'photography'],
  },
  {
    id: 'place_junipers_table',
    name: "Juniper's Table",
    address: '88 Avenue A, New York, NY 10009',
    description: 'Seasonal neighborhood restaurant with a long communal table.',
    interests: ['food_cooking', 'coffee_walks'],
  },
  {
    id: 'place_knife_and_board',
    name: 'Knife & Board Cooking School',
    address: '45 E 2nd St, New York, NY 10003',
    description: 'Hands-on cooking classes designed for small groups.',
    interests: ['food_cooking', 'crafts_diy'],
  },
  {
    id: 'place_greenmarket',
    name: 'Tompkins Square Greenmarket',
    address: 'Avenue A & E 7th St, New York, NY 10009',
    description: 'Weekly farmers market with local produce and prepared foods.',
    interests: ['food_cooking', 'parks_gardens'],
  },
  {
    id: 'place_hex_and_counter',
    name: 'Hex & Co. Board Game Cafe',
    address: '117 E 15th St, New York, NY 10003',
    description: 'Board game library with big tables, snacks, and staff picks.',
    interests: ['board_games', 'trivia_puzzles'],
  },
  {
    id: 'place_quizmasters',
    name: 'Quizmasters Trivia Bar',
    address: '210 E 5th St, New York, NY 10003',
    description: 'Low-key bar hosting team trivia and puzzle nights.',
    interests: ['trivia_puzzles', 'live_music'],
  },
  {
    id: 'place_bowery_ballroom',
    name: 'Bowery Ballroom',
    address: '6 Delancey St, New York, NY 10002',
    description: 'Intimate live-music venue with a balcony and great sightlines.',
    interests: ['live_music'],
  },
  {
    id: 'place_blue_note_jazz',
    name: 'Blue Note Jazz Club',
    address: '131 W 3rd St, New York, NY 10012',
    description: 'Legendary jazz club with nightly sets and dinner service.',
    interests: ['live_music', 'food_cooking'],
  },
  {
    id: 'place_village_cinema',
    name: 'Village East Cinema',
    address: '181-189 2nd Ave, New York, NY 10003',
    description: 'Historic indie cinema showing new releases and repertory films.',
    interests: ['film_cinema'],
  },
  {
    id: 'place_rooftop_films',
    name: 'Rooftop Films at Pier 35',
    address: '353 FDR Dr, New York, NY 10002',
    description: 'Outdoor summer screenings with skyline views.',
    interests: ['film_cinema', 'parks_gardens'],
  },
  {
    id: 'place_clayroom',
    name: 'The Clayroom',
    address: '75 E 4th St, New York, NY 10003',
    description: 'Pottery studio offering drop-in wheel throwing and hand-building.',
    interests: ['crafts_diy', 'art_museums'],
  },
  {
    id: 'place_sixth_street_garden',
    name: '6BC Botanical Garden',
    address: '624 E 6th St, New York, NY 10009',
    description: 'Volunteer-run community garden with shaded paths and art installations.',
    interests: ['parks_gardens', 'crafts_diy', 'photography'],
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
  place_tompkins_square_park: {
    type: 'park',
    neighborhoodLabel: 'Tompkins Square',
    approxWalkMinutes: 6,
    isIndoor: false,
    accessibilityNote: 'Paved paths throughout the park',
  },
  place_east_river_esplanade: {
    type: 'park',
    neighborhoodLabel: 'East River',
    approxWalkMinutes: 12,
    isIndoor: false,
    accessibilityNote: 'Paved waterfront path',
  },
  place_moma: {
    type: 'public_space',
    neighborhoodLabel: 'Midtown',
    approxWalkMinutes: 20,
    isIndoor: true,
    accessibilityNote: 'Elevators and accessible galleries',
  },
  place_met_museum: {
    type: 'public_space',
    neighborhoodLabel: 'Upper East Side',
    approxWalkMinutes: 25,
    isIndoor: true,
  },
  place_tenement_museum: {
    type: 'public_space',
    neighborhoodLabel: 'Lower East Side',
    approxWalkMinutes: 15,
    isIndoor: true,
  },
  place_nypl_tompkins: {
    type: 'library',
    neighborhoodLabel: 'Tompkins Square',
    approxWalkMinutes: 5,
    isIndoor: true,
  },
  place_word_bookstore: {
    type: 'public_space',
    neighborhoodLabel: 'East Village',
    approxWalkMinutes: 8,
    isIndoor: true,
  },
  place_ninth_street_espresso: {
    type: 'public_space',
    neighborhoodLabel: 'East Village',
    approxWalkMinutes: 7,
    isIndoor: true,
  },
  place_variety_roasters: {
    type: 'public_space',
    neighborhoodLabel: 'East Village',
    approxWalkMinutes: 6,
    isIndoor: true,
  },
  place_junipers_table: {
    type: 'public_space',
    neighborhoodLabel: 'Alphabet City',
    approxWalkMinutes: 9,
    isIndoor: true,
  },
  place_knife_and_board: {
    type: 'public_space',
    neighborhoodLabel: 'East Village',
    approxWalkMinutes: 10,
    isIndoor: true,
  },
  place_greenmarket: {
    type: 'plaza',
    neighborhoodLabel: 'Tompkins Square',
    approxWalkMinutes: 7,
    isIndoor: false,
  },
  place_hex_and_counter: {
    type: 'public_space',
    neighborhoodLabel: 'Union Square',
    approxWalkMinutes: 14,
    isIndoor: true,
    accessibilityNote: 'Step-free entrance',
  },
  place_quizmasters: {
    type: 'public_space',
    neighborhoodLabel: 'East Village',
    approxWalkMinutes: 8,
    isIndoor: true,
  },
  place_bowery_ballroom: {
    type: 'public_space',
    neighborhoodLabel: 'Lower East Side',
    approxWalkMinutes: 12,
    isIndoor: true,
  },
  place_blue_note_jazz: {
    type: 'public_space',
    neighborhoodLabel: 'Greenwich Village',
    approxWalkMinutes: 15,
    isIndoor: true,
  },
  place_village_cinema: {
    type: 'public_space',
    neighborhoodLabel: 'East Village',
    approxWalkMinutes: 9,
    isIndoor: true,
  },
  place_rooftop_films: {
    type: 'park',
    neighborhoodLabel: 'Lower East Side',
    approxWalkMinutes: 18,
    isIndoor: false,
  },
  place_clayroom: {
    type: 'public_space',
    neighborhoodLabel: 'East Village',
    approxWalkMinutes: 8,
    isIndoor: true,
  },
  place_sixth_street_garden: {
    type: 'community_garden',
    neighborhoodLabel: 'Alphabet City',
    approxWalkMinutes: 10,
    isIndoor: false,
    accessibilityNote: 'Open to the public during posted garden hours',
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
      venueId: 'place_nypl_tompkins',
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
      venueId: 'place_tompkins_square_park',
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
      venueId: 'place_east_river_esplanade',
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
      venueId: 'place_sixth_street_garden',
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
