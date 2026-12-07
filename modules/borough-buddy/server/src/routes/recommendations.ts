import { Router } from 'express';

const router = Router();

// The Deep Agents planner will be wired up here. It will load the demo group's
// preferences, call tools such as searchPlaces, and return an event proposal.
router.post('/', (_req, res) => {
  res.status(501).json({
    title: 'Not Implemented',
    detail: 'The event recommendation agent is not wired up yet.',
  });
});

export default router;
