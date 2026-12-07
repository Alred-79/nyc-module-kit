import { z } from 'zod';

/** Fields drafted by the model; identity and lifecycle fields are attached by the server. */
export const EventRecommendationDraftSchema = z.object({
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
});

/** Complete persisted shape. The server supplies all identity and lifecycle fields. */
export const EventRecommendationSchema = EventRecommendationDraftSchema.extend({
  id: z.string().min(1),
  groupId: z.string().min(1),
  status: z.literal('proposed'),
  isFollowUpOffer: z.literal(true),
});

export type EventRecommendationDraft = z.infer<typeof EventRecommendationDraftSchema>;
export type EventRecommendation = z.infer<typeof EventRecommendationSchema>;
