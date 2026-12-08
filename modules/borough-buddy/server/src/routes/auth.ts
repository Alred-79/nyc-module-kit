import { Router } from 'express';
import { z } from 'zod';

import { bearerToken } from '../auth';
import { prisma } from '../db';
import { asyncHandler, badRequest, unauthorized } from '../errors';
import { randomId } from '../ids';

const router = Router();

const sendOtpSchema = z.object({ email: z.email(), type: z.string().optional() });
const signInSchema = z.object({ email: z.email(), otp: z.string().min(1) });

// Mock auth: no email is sent and any non-empty code verifies. This mirrors the
// mobile app's mock adapter so the app can run in remote mode against this server.

router.post(
  '/email-otp/send-verification-otp',
  asyncHandler(async (req, res) => {
    const parsed = sendOtpSchema.safeParse(req.body);
    if (!parsed.success) throw badRequest('Enter a valid email address.');
    res.json({ status: 'ok' });
  }),
);

router.post(
  '/sign-in/email-otp',
  asyncHandler(async (req, res) => {
    const parsed = signInSchema.safeParse(req.body);
    if (!parsed.success) throw badRequest('Enter a valid email and code.');

    const email = parsed.data.email.trim().toLowerCase();
    let user = await prisma.user.findUnique({ where: { email } });
    user ??= await prisma.user.create({ data: { id: randomId('usr'), email } });

    const token = randomId('mock_tok');
    await prisma.session.create({ data: { token, userId: user.id } });

    res.json({ token, user: { id: user.id, email: user.email } });
  }),
);

router.get(
  '/get-session',
  asyncHandler(async (req, res) => {
    const token = bearerToken(req);
    const session = token
      ? await prisma.session.findUnique({ where: { token }, include: { user: true } })
      : null;
    if (!session) throw unauthorized();
    res.json({ user: { id: session.user.id, email: session.user.email } });
  }),
);

router.post(
  '/sign-out',
  asyncHandler(async (req, res) => {
    const token = bearerToken(req);
    if (token) await prisma.session.deleteMany({ where: { token } });
    res.status(204).end();
  }),
);

export default router;
