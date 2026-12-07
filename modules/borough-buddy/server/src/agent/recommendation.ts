import { z } from 'zod';

/**
 * The agent's structured response. Mirrors every scalar field on the Prisma Meetup model.
 * `isFollowUpOffer` is fixed to true because the event is for a pre-existing group, and a
 * new proposal always starts as `proposed`.
 */
export const EventRecommendationSchema = z.object({
  id: z.string().min(1).describe('Use the provided eventId exactly.'),
  groupId: z.string().min(1).describe('Use the provided group id exactly.'),
  title: z.string().min(1).max(120).describe('Short, specific event title.'),
  activitySummary: z
    .string()
    .min(1)
    .max(500)
    .describe('One to three sentences describing what the group will do.'),
  icebreakers: z
    .array(z.string().min(1))
    .min(1)
    .max(5)
    .describe('One to five short conversation-starter questions.'),
  venueId: z
    .string()
    .min(1)
    .describe('The id of a Place returned by searchPlaces. Never invent an id.'),
  startsAtIso: z.iso
    .datetime({ offset: true })
    .describe('Future start time as ISO 8601 with a UTC offset, in America/New_York.'),
  endsAtIso: z.iso
    .datetime({ offset: true })
    .describe('End time as ISO 8601 with a UTC offset; after startsAtIso.'),
  status: z.literal('proposed'),
  isFollowUpOffer: z.literal(true),
});

export type EventRecommendation = z.infer<typeof EventRecommendationSchema>;
