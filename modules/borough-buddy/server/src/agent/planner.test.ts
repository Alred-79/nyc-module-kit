import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import { buildPlannerContext, type PlanningGroup } from './planner';

describe('buildPlannerContext', () => {
  it('sends only shared planning options and omits resident-specific details', () => {
    const group = {
      members: [
        {
          user: {
            id: 'resident-private-id-one',
            firstName: 'PrivateNameOne',
            area: 'private-area-one',
            interests: [{ id: 'coffee_walks' }, { id: 'books_reading' }],
            availability: JSON.stringify([
              { day: 'sat', block: 'morning' },
              { day: 'sun', block: 'evening' },
            ]),
            maxWalkMinutes: 12,
            blockedUserIds: JSON.stringify(['blocked-resident-secret']),
          },
        },
        {
          user: {
            id: 'resident-private-id-two',
            firstName: 'PrivateNameTwo',
            area: 'private-area-two',
            interests: [{ id: 'coffee_walks' }, { id: 'art_museums' }],
            availability: JSON.stringify([
              { day: 'sat', block: 'morning' },
              { day: 'fri', block: 'evening' },
            ]),
            maxWalkMinutes: 7,
            blockedUserIds: '[]',
          },
        },
      ],
    } as unknown as Pick<PlanningGroup, 'members'>;

    const context = buildPlannerContext(group, new Date('2026-12-07T12:00:00.000Z'));
    assert.deepEqual(context, {
      memberCount: 2,
      sharedInterests: ['coffee_walks'],
      sharedAvailability: [{ day: 'sat', block: 'morning' }],
      nowIso: '2026-12-07T12:00:00.000Z',
      timezone: 'America/New_York',
    });

    const serialized = JSON.stringify(context);
    for (const privateValue of [
      'resident-private-id-one',
      'resident-private-id-two',
      'PrivateNameOne',
      'PrivateNameTwo',
      'private-area-one',
      'private-area-two',
      'sun',
      'fri',
      'blocked-resident-secret',
      'maxWalkMinutes',
    ]) {
      assert.equal(serialized.includes(privateValue), false, `${privateValue} leaked into planner context`);
    }
  });
});
