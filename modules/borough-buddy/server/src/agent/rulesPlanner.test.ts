import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import { planEventByRules } from './rulesPlanner';

function member(id: string, interests: string[], availability: { day: string; block: string }[]) {
  return {
    groupId: 'g',
    userId: id,
    user: { id, availability: JSON.stringify(availability), interests: interests.map((i) => ({ id: i, name: i })) },
  };
}

const weekendMorning = [{ day: 'sat', block: 'morning' }];
const group = {
  id: 'g',
  members: [
    member('a', ['coffee_walks', 'photography'], weekendMorning),
    member('b', ['coffee_walks'], weekendMorning),
    member('c', ['coffee_walks', 'photography'], weekendMorning),
    member('d', ['film_cinema'], weekendMorning),
  ],
} as unknown as Parameters<typeof planEventByRules>[0];

// Thursday 2026-12-10, noon in New York.
const now = new Date('2026-12-10T17:00:00Z');

describe('planEventByRules', () => {
  it('plans the most shared interest at a known place, next shared slot, in New York time', async () => {
    const plan = await planEventByRules(
      group,
      'mtg_1',
      async (interest) => (interest === 'coffee_walks' ? [{ id: 'place_park', name: 'The Park' }] : []),
      async () => 'Coffee walks',
      now,
    );
    assert.equal(plan.venueId, 'place_park');
    assert.equal(plan.title, 'Coffee walks at The Park');
    // Saturday 10:00 EST = 15:00 UTC, 90 minutes long.
    assert.equal(plan.startsAtIso, '2026-12-12T15:00:00.000Z');
    assert.equal(plan.endsAtIso, '2026-12-12T16:30:00.000Z');
    assert.equal(plan.status, 'proposed');
  });

  it('skips interests with no place and uses the next one', async () => {
    const plan = await planEventByRules(
      group,
      'mtg_2',
      async (interest) => (interest === 'photography' ? [{ id: 'place_garden', name: 'Garden' }] : []),
      async () => null,
      now,
    );
    assert.equal(plan.venueId, 'place_garden');
  });

  it('refuses when nothing is shared or no place fits', async () => {
    await assert.rejects(planEventByRules(group, 'm', async () => [], async () => null, now), /no_place/);
    const noTime = {
      id: 'g',
      members: [member('a', ['coffee_walks'], weekendMorning), member('b', ['coffee_walks'], [{ day: 'mon', block: 'evening' }])],
    } as unknown as Parameters<typeof planEventByRules>[0];
    await assert.rejects(planEventByRules(noTime, 'm', async () => [{ id: 'p', name: 'P' }], async () => null, now), /no_shared_time/);
  });
});
