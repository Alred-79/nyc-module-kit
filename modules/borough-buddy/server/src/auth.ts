import type { NextFunction, Request, Response } from 'express';

import { prisma } from './db';
import { unauthorized } from './errors';
import type { UserWithInterests } from './projections';

/** Extracts a bearer token from the Authorization header, or null when absent/malformed. */
export function bearerToken(req: Request): string | null {
  const header = req.headers.authorization;
  if (!header) return null;
  const [scheme, token] = header.split(' ');
  if (scheme?.toLowerCase() !== 'bearer' || !token) return null;
  return token;
}

/** Resolves the session token to a user and attaches both to the request. */
export async function authenticate(req: Request, res: Response, next: NextFunction): Promise<void> {
  const token = bearerToken(req);
  if (!token) {
    next(unauthorized());
    return;
  }
  try {
    const session = await prisma.session.findUnique({
      where: { token },
      include: { user: { include: { interests: true } } },
    });
    if (!session) {
      next(unauthorized());
      return;
    }
    req.token = token;
    req.user = session.user;
    next();
  } catch (error) {
    next(error);
  }
}

/** Returns the authenticated user or throws 401. Safe inside handlers behind `authenticate`. */
export function requireUser(req: Request): UserWithInterests {
  if (!req.user) throw unauthorized();
  return req.user;
}
