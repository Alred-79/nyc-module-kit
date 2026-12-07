import { Router } from 'express';

import { prisma } from '../db';
import { asyncHandler, notFound } from '../errors';
import { projectPlace, projectVenue } from '../projections';

const router = Router();

// The mobile app still calls `/venues/:id`; event locations are now Places.
router.get(
  '/:id',
  asyncHandler(async (req, res) => {
    const id = String(req.params.id);
    const place = await prisma.place.findUnique({ where: { id } });
    if (place) {
      res.json(projectPlace(place));
      return;
    }

    // Backward compatibility for any old records that still reference Venue.
    const venue = await prisma.venue.findUnique({ where: { id } });
    if (!venue) throw notFound();
    res.json(projectVenue(venue));
  }),
);

export default router;
