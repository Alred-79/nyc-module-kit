import { Router } from 'express';

import { prisma } from '../db';
import { asyncHandler, notFound } from '../errors';
import { projectVenue } from '../projections';

const router = Router();

router.get(
  '/:id',
  asyncHandler(async (req, res) => {
    const venue = await prisma.venue.findUnique({ where: { id: String(req.params.id) } });
    if (!venue) throw notFound();
    res.json(projectVenue(venue));
  }),
);

export default router;
