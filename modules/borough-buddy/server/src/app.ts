import cors from 'cors';
import express from 'express';

import { authenticate } from './auth';
import { errorHandler } from './errors';
import authRouter from './routes/auth';
import groupsRouter from './routes/groups';
import meRouter from './routes/me';
import meetupsRouter from './routes/meetups';
import recommendationsRouter from './routes/recommendations';
import venuesRouter from './routes/venues';

export function createApp(): express.Express {
  const app = express();

  app.disable('x-powered-by');
  // The web build of the Expo app calls this server cross-origin.
  app.use(cors());
  app.use(express.json());

  app.get('/health', (_req, res) => {
    res.json({ status: 'ok' });
  });

  // Mock auth endpoints (Better Auth-compatible paths the mobile remote adapter uses).
  app.use('/api/auth', authRouter);

  // Authenticated data endpoints, matching the mobile BoroughBuddyApi contract.
  app.use('/me', authenticate, meRouter);
  app.use('/meetups', authenticate, meetupsRouter);
  app.use('/venues', authenticate, venuesRouter);
  app.use('/groups', authenticate, groupsRouter);
  app.use('/getEventRecommendations', authenticate, recommendationsRouter);

  app.use((_req, res) => {
    res.status(404).json({ title: 'Not Found', detail: 'No such endpoint.' });
  });
  app.use(errorHandler);

  return app;
}
