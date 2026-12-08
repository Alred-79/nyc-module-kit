import { tool } from '@langchain/core/tools';
import { z } from 'zod';

import { InterestTagSchema } from '../contracts';
import { prisma } from '../db';

/**
 * Finds candidate event locations for a single interest.
 *
 * The agent passes an interest ID (the stable key used by the Interest table), e.g.
 * `searchPlaces({ interest: 'board_games' })` returns Hex & Co. and similar spots.
 */
export const searchPlaces = tool(
  async ({ interest }) => {
    const places = await prisma.place.findMany({
      where: { interests: { some: { id: interest } } },
      include: { interests: { orderBy: { id: 'asc' } } },
      orderBy: { name: 'asc' },
    });

    return JSON.stringify({
      interest,
      count: places.length,
      places: places.map((place) => ({
        id: place.id,
        name: place.name,
        address: place.address,
        description: place.description,
        interests: place.interests.map((tag) => tag.id),
      })),
    });
  },
  {
    name: 'searchPlaces',
    description:
      'Find good locations to host an event for a given interest. ' +
      'Pass the interest ID (e.g. "board_games", "art_museums"), not its display name or description. ' +
      'Returns place name, address, description, and its interest tags.',
    schema: z.object({
      interest: InterestTagSchema.describe(
        'Interest ID to search by, e.g. "board_games", "coffee_walks", or "art_museums".',
      ),
    }),
  },
);

export const agentTools = [searchPlaces];
