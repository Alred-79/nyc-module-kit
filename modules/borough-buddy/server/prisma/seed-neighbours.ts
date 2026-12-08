import 'dotenv/config';

import { PrismaClient } from '@prisma/client';

import type { AvailabilitySlot, InterestTag, NeighborhoodArea } from '../src/contracts';

/**
 * Demo-only: adds 10 made-up East Village neighbours who are not in any group yet, so the
 * pool reaches the 15-person minimum and POST /groups/form can form a fresh group with
 * Maya. Run after `pnpm db:seed`. Safe to run twice (upserts by id).
 */
const prisma = new PrismaClient();

interface Neighbour {
  key: string;
  firstName: string;
  area: NeighborhoodArea;
  interests: InterestTag[];
  availability: AvailabilitySlot[];
  indoorOutdoor: 'indoor' | 'outdoor' | 'either';
}

const weekendMornings: AvailabilitySlot[] = [
  { day: 'sat', block: 'morning' },
  { day: 'sun', block: 'morning' },
];
const weeknightEvenings: AvailabilitySlot[] = [
  { day: 'wed', block: 'evening' },
  { day: 'thu', block: 'evening' },
];

const NEIGHBOURS: Neighbour[] = [
  // Early risers who like coffee walks and photos, close to Maya.
  { key: 'sofia', firstName: 'Sofia', area: 'alphabet_city', interests: ['coffee_walks', 'photography', 'parks_gardens'], availability: weekendMornings, indoorOutdoor: 'outdoor' },
  { key: 'jamal', firstName: 'Jamal', area: 'tompkins_square', interests: ['coffee_walks', 'photography', 'running_walking'], availability: weekendMornings, indoorOutdoor: 'outdoor' },
  { key: 'elena', firstName: 'Elena', area: 'alphabet_city', interests: ['photography', 'parks_gardens', 'books_reading'], availability: weekendMornings, indoorOutdoor: 'either' },
  { key: 'omar', firstName: 'Omar', area: 'tompkins_square', interests: ['coffee_walks', 'parks_gardens', 'books_reading'], availability: weekendMornings, indoorOutdoor: 'outdoor' },
  // Weeknight game-night people near Astor Place.
  { key: 'grace', firstName: 'Grace', area: 'astor_place', interests: ['board_games', 'trivia_puzzles', 'film_cinema'], availability: weeknightEvenings, indoorOutdoor: 'indoor' },
  { key: 'theo', firstName: 'Theo', area: 'cooper_square', interests: ['board_games', 'trivia_puzzles'], availability: weeknightEvenings, indoorOutdoor: 'indoor' },
  { key: 'nina', firstName: 'Nina', area: 'astor_place', interests: ['trivia_puzzles', 'live_music', 'board_games'], availability: weeknightEvenings, indoorOutdoor: 'indoor' },
  { key: 'ravi', firstName: 'Ravi', area: 'st_marks', interests: ['board_games', 'film_cinema'], availability: weeknightEvenings, indoorOutdoor: 'either' },
  { key: 'aisha', firstName: 'Aisha', area: 'cooper_square', interests: ['trivia_puzzles', 'board_games', 'food_cooking'], availability: weeknightEvenings, indoorOutdoor: 'indoor' },
  { key: 'ben', firstName: 'Ben', area: 'east_village_north', interests: ['film_cinema', 'live_music', 'board_games'], availability: weeknightEvenings, indoorOutdoor: 'either' },
];

async function main(): Promise<void> {
  for (const n of NEIGHBOURS) {
    const data = {
      email: `${n.key}@demo.boroughbuddy.test`,
      tagline: '',
      isDemo: true,
      firstName: n.firstName,
      ageEligible22To35: true,
      area: n.area,
      interests: { set: n.interests.map((id) => ({ id })) },
      availability: JSON.stringify(n.availability),
      preferredGroupSize: 6,
      maxWalkMinutes: 15,
      indoorOutdoor: n.indoorOutdoor,
      meetupInviteConsent: true,
      notificationsEnabled: true,
      onboardingCompleted: true,
    };
    await prisma.user.upsert({
      where: { id: `usr_${n.key}` },
      update: data,
      create: { id: `usr_${n.key}`, ...data, interests: { connect: n.interests.map((id) => ({ id })) } },
    });
  }
  console.log(`Added ${NEIGHBOURS.length} demo neighbours with no groups yet.`);
}

main()
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  })
  .finally(() => prisma.$disconnect());
