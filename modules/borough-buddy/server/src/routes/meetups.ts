import { Router } from 'express';

import { requireUser } from '../auth';
import { MIN_CONFIRMED_ATTENDEES } from '../constants';
import { RsvpDecisionSchema } from '../contracts';
import { prisma } from '../db';
import { asyncHandler, badRequest, conflict, notFound } from '../errors';
import {
  isActive,
  meetupInclude,
  projectMeetup,
} from '../projections';

const router = Router();

async function findMeetupForMember(meetupId: string, userId: string) {
  const meetup = await prisma.meetup.findUnique({
    where: { id: meetupId },
    include: meetupInclude,
  });
  // Meetups outside the viewer's groups look identical to missing ones.
  if (!meetup || !meetup.group.members.some((member) => member.userId === userId)) {
    throw notFound();
  }
  return meetup;
}

router.get(
  '/:id',
  asyncHandler(async (req, res) => {
    const user = requireUser(req);
    const meetup = await findMeetupForMember(String(req.params.id), user.id);
    res.json(projectMeetup(meetup, user.id));
  }),
);

router.post(
  '/:id/rsvp',
  asyncHandler(async (req, res) => {
    const user = requireUser(req);
    const decision = RsvpDecisionSchema.safeParse((req.body ?? {}).decision);
    if (!decision.success) throw badRequest('Choose accept or decline.');

    const meetup = await findMeetupForMember(String(req.params.id), user.id);
    if (!isActive(meetup, Date.now())) {
      throw conflict('This meetup is no longer open.');
    }

    await prisma.rsvp.upsert({
      where: { meetupId_userId: { meetupId: meetup.id, userId: user.id } },
      create: { meetupId: meetup.id, userId: user.id, status: decision.data },
      update: { status: decision.data },
    });

    if (meetup.status === 'proposed') {
      const accepted = await prisma.rsvp.count({
        where: { meetupId: meetup.id, status: 'accepted' },
      });
      if (accepted >= MIN_CONFIRMED_ATTENDEES) {
        await prisma.meetup.update({
          where: { id: meetup.id },
          data: { status: 'confirmed' },
        });
      }
    }

    const fresh = await prisma.meetup.findUniqueOrThrow({
      where: { id: meetup.id },
      include: meetupInclude,
    });
    res.json(projectMeetup(fresh, user.id));
  }),
);

export default router;
