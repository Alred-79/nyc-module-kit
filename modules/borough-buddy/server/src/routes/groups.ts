import { Router } from 'express';
import { z } from 'zod';

import { requireUser } from '../auth';
import { prisma } from '../db';
import { asyncHandler, badRequest } from '../errors';
import { formNewGroups } from '../matching/formGroups';

/**
 * POST /groups/form: run the deterministic matcher over everyone eligible and form new
 * groups of 4-6 from people who do not already share a group. Event creation stays with
 * the planner route (POST /getEventRecommendations with the new groupId).
 *
 * Body: { persist?: boolean (default false, dry run), demo?: boolean (allow an all-demo
 * pool to skip the 15-person rule; logged) }.
 *
 * The response never lists other people's ids, homes, schedules or blocks: only each new
 * group's id, name, shared tags, shared slots, scores, candidate places, size, and
 * whether the caller is in it.
 */
const router = Router();

const BodySchema = z.object({
  persist: z.boolean().optional(),
  demo: z.boolean().optional(),
});

router.post(
  '/form',
  asyncHandler(async (req, res) => {
    const user = requireUser(req);
    const parsed = BodySchema.safeParse(req.body ?? {});
    if (!parsed.success) throw badRequest('persist and demo must be booleans.');

    const result = await formNewGroups(prisma, {
      persist: parsed.data.persist ?? false,
      allowDemoExemption: parsed.data.demo ?? false,
    });

    res.status(parsed.data.persist ? 201 : 200).json({
      persisted: parsed.data.persist ?? false,
      groups: result.groups.map(({ groupId, name, candidate }) => ({
        groupId,
        candidateId: candidate.candidateId,
        name,
        memberCount: candidate.memberIds.length,
        includesYou: candidate.memberIds.includes(user.id),
        activityTags: candidate.activityTags,
        timeSlots: candidate.timeSlots,
        scores: candidate.scores,
        placeIds: candidate.placeIds,
      })),
      log: result.log,
    });
  }),
);

export default router;
