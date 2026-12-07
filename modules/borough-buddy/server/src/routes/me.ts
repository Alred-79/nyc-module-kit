import { Router } from 'express';

import { requireUser } from '../auth';
import {
  SafetyActionRequestSchema,
  SafetyActionResponseSchema,
  UpdatePersonalizationInputSchema,
  UpdateProfileInputSchema,
  UserProfileSchema,
} from '../contracts';
import { prisma } from '../db';
import { asyncHandler, badRequest } from '../errors';
import { randomId } from '../ids';
import { parseJson } from '../json';
import {
  buildHomeFeed,
  groupInclude,
  projectGroup,
  projectProfile,
} from '../projections';

const router = Router();

router.get(
  '/',
  asyncHandler(async (req, res) => {
    res.json(projectProfile(requireUser(req)));
  }),
);

router.put(
  '/profile',
  asyncHandler(async (req, res) => {
    const user = requireUser(req);
    const parsed = UpdateProfileInputSchema.safeParse(req.body);
    if (!parsed.success) throw badRequest('Some profile fields are invalid.');

    const merged = { ...projectProfile(user), ...parsed.data };
    const next = UserProfileSchema.safeParse(merged);
    if (!next.success) throw badRequest('Some profile fields are invalid.');

    const completing = !user.onboardingCompleted && next.data.onboardingCompleted;
    if (completing && !next.data.meetupInviteConsent) {
      throw badRequest('Meetup invitations must be allowed to finish onboarding.');
    }

    const updated = await prisma.user.update({
      where: { id: user.id },
      data: {
        firstName: next.data.firstName,
        ageEligible22To35: next.data.ageEligible22To35,
        area: next.data.area,
        interests: { set: next.data.interests.map((id) => ({ id })) },
        availability: JSON.stringify(next.data.availability),
        preferredGroupSize: next.data.preferredGroupSize,
        maxWalkMinutes: next.data.maxWalkMinutes,
        indoorOutdoor: next.data.indoorOutdoor,
        meetupInviteConsent: next.data.meetupInviteConsent,
        notificationsEnabled: next.data.notificationsEnabled,
        onboardingCompleted: next.data.onboardingCompleted,
        currentHobbies: next.data.currentHobbies,
        dreamActivity: next.data.dreamActivity,
        idealCompanions: next.data.idealCompanions,
        additionalContext: next.data.additionalContext,
      },
      include: { interests: true },
    });

    res.json(projectProfile(updated));
  }),
);

router.put(
  '/personalization',
  asyncHandler(async (req, res) => {
    const user = requireUser(req);
    const parsed = UpdatePersonalizationInputSchema.safeParse(req.body);
    if (!parsed.success) throw badRequest('Some personalization fields are invalid.');

    const merged = { ...projectProfile(user), ...parsed.data };
    const next = UserProfileSchema.safeParse(merged);
    if (!next.success) throw badRequest('Some personalization fields are invalid.');

    const updated = await prisma.user.update({
      where: { id: user.id },
      data: {
        currentHobbies: next.data.currentHobbies,
        dreamActivity: next.data.dreamActivity,
        idealCompanions: next.data.idealCompanions,
        additionalContext: next.data.additionalContext,
      },
      include: { interests: true },
    });

    res.json(projectProfile(updated));
  }),
);

router.get(
  '/home',
  asyncHandler(async (req, res) => {
    res.json(await buildHomeFeed(requireUser(req)));
  }),
);

router.get(
  '/groups',
  asyncHandler(async (req, res) => {
    const user = requireUser(req);
    const groups = await prisma.group.findMany({
      where: { members: { some: { userId: user.id } } },
      include: groupInclude,
    });
    res.json(groups.map((group) => projectGroup(group, user)));
  }),
);

router.post(
  '/safety-actions',
  asyncHandler(async (req, res) => {
    const user = requireUser(req);
    const parsed = SafetyActionRequestSchema.safeParse(req.body);
    if (!parsed.success) throw badRequest('That safety action is invalid.');
    const action = parsed.data;

    if (action.type === 'block_user') {
      const blocked = new Set(parseJson<string[]>(user.blockedUserIds, []));
      blocked.add(action.targetUserId);
      await prisma.user.update({
        where: { id: user.id },
        data: { blockedUserIds: JSON.stringify([...blocked]) },
      });
    }

    const referenceId = randomId('ref');
    await prisma.safetyAction.create({
      data: {
        referenceId,
        userId: user.id,
        type: action.type,
        category: action.type === 'report_issue' ? action.category : null,
        details: action.type === 'report_issue' ? action.details : null,
        meetupId: action.type === 'report_issue' ? (action.meetupId ?? null) : null,
        targetUserId:
          action.type === 'block_user'
            ? action.targetUserId
            : action.type === 'report_issue'
              ? (action.targetUserId ?? null)
              : null,
      },
    });

    res.json(SafetyActionResponseSchema.parse({ status: 'received', referenceId }));
  }),
);

export default router;
