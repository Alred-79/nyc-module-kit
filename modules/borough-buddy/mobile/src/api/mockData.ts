// Made-up demo residents only. Venues are real public places; no coordinates are stored.
import type {
  InterestTag,
  MeetupStatus,
  PublicVenueSummary,
  RsvpStatus,
  UserProfile,
} from '@/api/contracts';
import {
  addDaysToDateKey,
  nextWeekdayDateKey,
  pilotDateKey,
  pilotLocalToUtcIso,
} from '@/utils/dates';

/** Private backend-side record. Never returned directly; the mock client projects public shapes. */
export interface MockResident {
  email: string;
  /** Short persona description for the demo sign-in switcher only. */
  tagline: string;
  isDemoPersona: boolean;
  profile: UserProfile;
  blockedUserIds: string[];
}

export interface MockGroup {
  id: string;
  name: string;
  memberIds: string[];
  hasUnreadMessages: boolean;
}

export interface MockMeetup {
  id: string;
  groupId: string;
  title: string;
  activitySummary: string;
  icebreakers: string[];
  venueId: string;
  startsAtIso: string;
  endsAtIso: string;
  status: MeetupStatus;
  isFollowUpOffer: boolean;
  rsvps: Record<string, RsvpStatus>;
}

export interface MockDevSettings {
  forceEmptyNearby: boolean;
  simulateError: boolean;
}

export interface MockDb {
  version: 1;
  seededAtIso: string;
  residents: Record<string, MockResident>;
  venues: PublicVenueSummary[];
  groups: MockGroup[];
  meetups: MockMeetup[];
  sessions: Record<string, string>;
  safetyActions: { referenceId: string; type: string; atIso: string }[];
  dev: MockDevSettings;
}

/** A proposed meetup becomes confirmed once this many members accept. */
export const MIN_CONFIRMED_ATTENDEES = 3;

export const DEMO_EMAIL_DOMAIN = 'demo.boroughbuddy.test';

export const VENUES: PublicVenueSummary[] = [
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

interface PersonaSeed {
  key: string;
  firstName: string;
  tagline: string;
  area: UserProfile['area'];
  interests: InterestTag[];
  availability: UserProfile['availability'];
  preferredGroupSize: UserProfile['preferredGroupSize'];
  maxWalkMinutes: UserProfile['maxWalkMinutes'];
  indoorOutdoor: UserProfile['indoorOutdoor'];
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
    currentHobbies:
      'Reading fiction, visiting galleries, and keeping a list of every good bakery nearby.',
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

export const userIdFor = (key: string) => `usr_${key}`;

export const DEMO_USER_IDS = PERSONAS.map((p) => userIdFor(p.key));

function buildResident(p: PersonaSeed): MockResident {
  return {
    email: `${p.key}@${DEMO_EMAIL_DOMAIN}`,
    tagline: p.tagline,
    isDemoPersona: true,
    blockedUserIds: [],
    profile: {
      id: userIdFor(p.key),
      firstName: p.firstName,
      ageEligible22To35: true,
      area: p.area,
      interests: p.interests,
      availability: p.availability,
      preferredGroupSize: p.preferredGroupSize,
      maxWalkMinutes: p.maxWalkMinutes,
      indoorOutdoor: p.indoorOutdoor,
      meetupInviteConsent: true,
      notificationsEnabled: true,
      onboardingCompleted: true,
      currentHobbies: p.currentHobbies,
      dreamActivity: p.dreamActivity,
      idealCompanions: p.idealCompanions,
      additionalContext: p.additionalContext,
    },
  };
}

export function createEmptyProfile(id: string): UserProfile {
  return {
    id,
    firstName: '',
    ageEligible22To35: false,
    area: null,
    interests: [],
    availability: [],
    preferredGroupSize: 5,
    maxWalkMinutes: 10,
    indoorOutdoor: 'either',
    meetupInviteConsent: false,
    notificationsEnabled: true,
    onboardingCompleted: false,
    currentHobbies: '',
    dreamActivity: '',
    idealCompanions: '',
    additionalContext: '',
  };
}

const maya = userIdFor('maya');
const devon = userIdFor('devon');
const priya = userIdFor('priya');
const lucas = userIdFor('lucas');
const hannah = userIdFor('hannah');
const kenji = userIdFor('kenji');

export const GROUP_IDS = {
  tompkinsMornings: 'grp_tompkins_mornings',
  alphabetPhoto: 'grp_alphabet_photo',
} as const;

export const MEETUP_IDS = {
  firstBookSwap: 'mtg_first_book_swap',
  coffeeWalk: 'mtg_coffee_walk',
  photoWalk: 'mtg_photo_walk',
  gardenFollowUp: 'mtg_garden_follow_up',
} as const;

const SATURDAY = 6;
const SUNDAY = 0;

/**
 * Builds a fresh demo database with meetup dates relative to `now` in New York time.
 * Meetups land on weekdays every group member is free (Sunday crew: Sunday mornings;
 * photo walkers: Saturday afternoons) so titles that name the day stay true.
 */
export function createSeedDb(now: Date = new Date()): MockDb {
  const today = pilotDateKey(now);
  const at = (dateKey: string, time: string) => pilotLocalToUtcIso(dateKey, time);
  const photoWalkDay = nextWeekdayDateKey(today, SATURDAY, 1);
  const coffeeWalkDay = nextWeekdayDateKey(today, SUNDAY, 2);
  const followUpDay = addDaysToDateKey(coffeeWalkDay, 7);
  const bookSwapDay = addDaysToDateKey(coffeeWalkDay, -14);

  const residents: Record<string, MockResident> = {};
  for (const persona of PERSONAS) {
    residents[userIdFor(persona.key)] = buildResident(persona);
  }

  return {
    version: 1,
    seededAtIso: now.toISOString(),
    residents,
    venues: VENUES,
    groups: [
      {
        id: GROUP_IDS.tompkinsMornings,
        name: 'Sunday Morning Crew',
        memberIds: [maya, devon, priya, lucas, hannah],
        hasUnreadMessages: true,
      },
      {
        id: GROUP_IDS.alphabetPhoto,
        name: 'Downtown Photo Walkers',
        memberIds: [maya, kenji, hannah, lucas],
        hasUnreadMessages: false,
      },
    ],
    meetups: [
      {
        id: MEETUP_IDS.firstBookSwap,
        groupId: GROUP_IDS.tompkinsMornings,
        title: 'Sunday morning book swap',
        activitySummary: 'Bring a book you loved and leave with a new one.',
        icebreakers: ['What book do you recommend to everyone?'],
        venueId: 'ven_nb_library',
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
        },
      },
      {
        id: MEETUP_IDS.coffeeWalk,
        groupId: GROUP_IDS.tompkinsMornings,
        title: 'Sunday morning coffee walk',
        activitySummary: 'Grab a coffee on your way and take a slow loop around the park together.',
        icebreakers: [
          'What was the first spot you found when you moved to New Brunswick?',
          'Best coffee within a five-minute walk?',
          'What’s one thing you want to try in the neighborhood this season?',
        ],
        venueId: 'ven_kossuth_park',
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
        },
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
        venueId: 'ven_zimmerli',
        startsAtIso: at(photoWalkDay, '14:00'),
        endsAtIso: at(photoWalkDay, '15:30'),
        status: 'confirmed',
        isFollowUpOffer: false,
        rsvps: {
          [maya]: 'accepted',
          [kenji]: 'accepted',
          [hannah]: 'accepted',
          [lucas]: 'pending',
        },
      },
      {
        id: MEETUP_IDS.gardenFollowUp,
        groupId: GROUP_IDS.tompkinsMornings,
        title: 'Round two: Sunday morning in the garden',
        activitySummary:
          'Your group clicked at the book swap. Want to meet again among the plants?',
        icebreakers: ['What’s something new you read since the book swap?'],
        venueId: 'ven_feaster_park',
        startsAtIso: at(followUpDay, '11:00'),
        endsAtIso: at(followUpDay, '12:30'),
        status: 'proposed',
        isFollowUpOffer: true,
        rsvps: {},
      },
    ],
    sessions: {},
    safetyActions: [],
    dev: { forceEmptyNearby: false, simulateError: false },
  };
}
