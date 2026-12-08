import { Router } from 'express';
import { z } from 'zod';

import { plannerModelConfigured } from '../agent/model';
import { planEvent } from '../agent/planner';
import { requireUser } from '../auth';
import { prisma } from '../db';
import { asyncHandler, badGateway, badRequest, notFound, serviceUnavailable } from '../errors';
import { randomId } from '../ids';
import { meetupInclude, projectMeetup } from '../projections';

const router = Router();

const GroupRequestSchema = z.object({ groupId: z.string().min(1) });

router.post(
  '/',
  asyncHandler(async (req, res) => {
    const user = requireUser(req);
    const body = (req.body ?? {}) as Record<string, unknown>;
    const parsed = GroupRequestSchema.safeParse({ groupId: body.groupId ?? body.groupID });

    if (!parsed.success) throw badRequest('groupId is required.');

    if (!plannerModelConfigured()) {
      throw serviceUnavailable('The event planner is not configured.');
    }

    const group = await prisma.group.findUnique({
      where: { id: parsed.data.groupId },
      include: {
        members: { include: { user: { include: { interests: true } } } },
        meetups: { select: { id: true, title: true, status: true, startsAtIso: true } },
      },
    });

    if (!group || !group.members.some((member) => member.userId === user.id)) {
      throw notFound('Group not found.');
    }

    const eventId = randomId('mtg');
    let draft;
    try {
      draft = await planEvent(group, eventId);
    } catch (error) {
      console.error('Event planner failed', error);
      throw badGateway('The event planner could not create a proposal.');
    }

    const place = await prisma.place.findUnique({
      where: { id: draft.venueId },
      include: { interests: true },
    });
    if (!place) throw badGateway('The event planner chose an unknown place.');

    const startsAt = new Date(draft.startsAtIso);
    const endsAt = new Date(draft.endsAtIso);
    if (
      Number.isNaN(startsAt.getTime()) ||
      Number.isNaN(endsAt.getTime()) ||
      endsAt.getTime() <= startsAt.getTime()
    ) {
      throw badGateway('The event planner returned an invalid time range.');
    }
    if (startsAt.getTime() <= Date.now()) {
      throw badGateway('The event planner returned a time in the past.');
    }

    const meetup = await prisma.meetup.create({
      data: {
        id: eventId,
        groupId: group.id,
        title: draft.title,
        activitySummary: draft.activitySummary,
        icebreakers: JSON.stringify(draft.icebreakers),
        venueId: place.id,
        startsAtIso: startsAt,
        endsAtIso: endsAt,
        status: draft.status,
        isFollowUpOffer: draft.isFollowUpOffer,
        interests: { connect: place.interests.map(({ id }) => ({ id })) },
      },
      include: meetupInclude,
    });

    res.status(201).json(projectMeetup(meetup, user.id));
  }),
);

export default router;
