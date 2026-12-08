import { Router } from 'express';
import { z } from 'zod';

import { requireUser } from '../auth';
import { prisma } from '../db';
import { asyncHandler, badRequest } from '../errors';
import { planEventByRules } from '../agent/rulesPlanner';
import { formGroupsAgentic, formNewGroups } from '../matching/formGroups';

/**
 * POST /groups/form: run the deterministic matcher over everyone eligible and form new
 * groups of 4-6 from people who do not already share a group. Event creation stays with
 * the planner route (POST /getEventRecommendations with the new groupId).
 *
 * Body: { persist?: boolean (default false, dry run), demo?: boolean (allow an all-demo
 * pool to skip the 15-person rule; logged), agent?: boolean }.
 *
 * agent: true runs the same matcher, then lets the agent choose, name and explain one of
 * the rule-passing cohorts and draft its first meetup. Any model failure falls back to the
 * matcher's choice and the rule-based planner. Only cohorts that include the caller are
 * considered. This mode always saves the group.
 *
 * The response never lists other people's ids, homes, schedules or blocks: only each new
 * group's id, name, shared tags, shared slots, scores, candidate places, size, and
 * whether the caller is in it.
 */
const router = Router();

const BodySchema = z.object({
  persist: z.boolean().optional(),
  demo: z.boolean().optional(),
  agent: z.boolean().optional(),
});

router.post(
  '/form',
  asyncHandler(async (req, res) => {
    const user = requireUser(req);
    const parsed = BodySchema.safeParse(req.body ?? {});
    if (!parsed.success) throw badRequest('persist, demo and agent must be booleans.');

    if (parsed.data.agent) {
      const result = await formGroupsAgentic(prisma, {
        allowDemoExemption: parsed.data.demo ?? false,
        forMemberId: user.id,
        fallbackPlan: (group, eventId) => planEventByRules(group, eventId),
      });
      // The log holds counts and decisions only (no ids or profile data).
      for (const line of result.log) console.info(`[groups/form] ${line}`);
      res.status(201).json({
        persisted: true,
        groups: result.groups
          .filter((group) => group.memberIds.includes(user.id))
          .map(({ groupId, name, reason, chosenBy, plannedBy, meetupId, memberIds }) => ({
            groupId,
            name,
            reason,
            chosenBy,
            plannedBy,
            meetupId,
            memberCount: memberIds.length,
          })),
      });
      return;
    }

    const result = await formNewGroups(prisma, {
      persist: parsed.data.persist ?? false,
      allowDemoExemption: parsed.data.demo ?? false,
    });
    const groupsForViewer = result.groups.filter(({ candidate }) =>
      candidate.memberIds.includes(user.id),
    );

    res.status(parsed.data.persist ? 201 : 200).json({
      persisted: parsed.data.persist ?? false,
      groups: groupsForViewer.map(({ groupId, name, candidate }) => ({
        groupId,
        name,
        memberCount: candidate.memberIds.length,
        activityTags: candidate.activityTags,
        timeSlots: candidate.timeSlots,
        placeIds: candidate.placeIds,
      })),
    });
  }),
);

export default router;
