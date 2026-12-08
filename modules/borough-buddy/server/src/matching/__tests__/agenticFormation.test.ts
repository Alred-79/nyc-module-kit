import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import type { PrismaClient } from '@prisma/client';

import { chooseCohort, formGroupsAgentic, planNewGroups, type PlannedGroup } from '../formGroups';

const ids = (n: number) => Array.from({ length: n }, (_, i) => `u${String(i).padStart(2, '0')}`);

function user(id: string) {
  return {
    id,
    email: `${id}@x.test`,
    tagline: '',
    isDemo: false,
    firstName: `Secret${id}`,
    ageEligible22To35: true,
    onboardingCompleted: true,
    meetupInviteConsent: true,
    notificationsEnabled: true,
    area: 'fifth_ward',
    availability: JSON.stringify([{ day: 'sat', block: 'morning' }, { day: 'sun', block: 'morning' }]),
    preferredGroupSize: 6,
    maxWalkMinutes: 10,
    indoorOutdoor: 'either',
    blockedUserIds: '[]',
    currentHobbies: 'private hobby text',
    dreamActivity: '',
    idealCompanions: '',
    additionalContext: '',
    createdAt: new Date(),
    updatedAt: new Date(),
    interests: [
      { id: 'coffee_walks', name: 'Coffee walks' },
      { id: 'books_reading', name: 'Books' },
    ],
  };
}

function candidates(n = 16): PlannedGroup[] {
  return planNewGroups({ users: ids(n).map(user), existingGroups: [], places: [{ id: 'p', supports: [] }] }).groups;
}

describe('chooseCohort', () => {
  it('lets the agent choose, name and explain a rule-passing cohort', async () => {
    const groups = candidates();
    assert.ok(groups.length >= 2);
    let seen = '';
    const choice = await chooseCohort(groups, [], async (ctx) => {
      seen = JSON.stringify(ctx);
      return { candidateIndex: 1, name: 'Saturday book walkers', reason: 'They all like books and coffee.' };
    });
    assert.equal(choice!.candidate, groups[1]);
    assert.equal(choice!.name, 'Saturday book walkers');
    assert.equal(choice!.reason, 'They all like books and coffee.');
    assert.equal(choice!.chosenBy, 'agent');
    // The model saw no ids, names, free text or full schedules.
    assert.ok(!/Secret|private hobby|firstName|currentHobbies/.test(seen));
    for (const g of groups) for (const id of g.memberIds) assert.ok(!seen.includes(id));
  });

  for (const [label, rank] of [
    ['throws', async () => { throw new Error('model down'); }],
    ['returns an out-of-range index', async () => ({ candidateIndex: 99 })],
    ['tries to pick members', async () => ({ candidateIndex: 0, memberIds: ['u00', 'u01', 'u02', 'u03'] })],
    ['returns nothing', async () => undefined],
  ] as const) {
    it(`falls back to the matcher when the model ${label}`, async () => {
      const groups = candidates();
      const log: string[] = [];
      const choice = await chooseCohort(groups, log, rank);
      assert.equal(choice!.candidate, groups[0]);
      assert.equal(choice!.chosenBy, 'matcher');
      assert.equal(choice!.reason, null);
      assert.ok(log.some((l) => l.includes('matcher choice used')));
    });
  }

  it('drops unsafe model text but keeps the choice', async () => {
    const groups = candidates();
    const choice = await chooseCohort(groups, [], async () => ({
      candidateIndex: 0,
      name: '<script>alert(1)</script>',
      reason: 'Visit https://evil.example',
    }));
    assert.equal(choice!.chosenBy, 'agent');
    assert.match(choice!.name, /^[A-Z][a-z ]+ crew$/);
    assert.equal(choice!.reason, null);
  });

  it('returns null when no cohort passes the rules', async () => {
    assert.equal(await chooseCohort([], [], async () => ({ candidateIndex: 0 })), null);
  });
});

function fakePrisma(users = ids(16).map(user)) {
  const writes = { groups: [] as unknown[], meetups: [] as unknown[] };
  const tx = {
    group: { create: async (a: { data: unknown }) => void writes.groups.push(a.data) },
    meetup: { create: async (a: { data: unknown }) => void writes.meetups.push(a.data) },
  };
  const prisma = {
    user: { findMany: async () => users },
    group: { findMany: async () => [] },
    place: {
      findMany: async () => [{ id: 'place_park' }],
      findUnique: async ({ where }: { where: { id: string } }) =>
        where.id === 'place_park' ? { id: 'place_park', interests: [{ id: 'coffee_walks' }] } : null,
    },
    $transaction: async (fn: (t: typeof tx) => Promise<void>) => fn(tx),
  } as unknown as PrismaClient;
  return { prisma, writes };
}

const future = (h: number) => new Date(Date.now() + h * 3600_000).toISOString();
const goodDraft = (eventId: string) => ({
  id: eventId, groupId: 'g', title: 'Coffee walk', activitySummary: 'Walk.', icebreakers: ['Hi?'],
  venueId: 'place_park', startsAtIso: future(48), endsAtIso: future(49),
  status: 'proposed' as const, isFollowUpOffer: true as const,
});

describe('formGroupsAgentic', () => {
  it('saves the chosen group and its meetup', async () => {
    const { prisma, writes } = fakePrisma();
    const r = await formGroupsAgentic(prisma, {
      rank: async () => ({ candidateIndex: 0, name: 'Coffee crew', reason: 'Shared mornings.' }),
      plan: async (_g, eventId) => goodDraft(eventId),
    });
    assert.equal(r.groups.length, 1);
    assert.equal(r.groups[0]!.eventCreated, true);
    assert.equal(r.groups[0]!.name, 'Coffee crew');
    assert.equal(r.groups[0]!.plannedBy, 'agent');
    assert.equal(writes.groups.length, 1);
    assert.equal(writes.meetups.length, 1);
  });

  it('still saves the matcher group when both models fail', async () => {
    const { prisma, writes } = fakePrisma();
    const r = await formGroupsAgentic(prisma, {
      rank: async () => { throw new Error('down'); },
      plan: async () => { throw new Error('down'); },
    });
    assert.equal(r.groups.length, 1);
    assert.equal(r.groups[0]!.chosenBy, 'matcher');
    assert.equal(r.groups[0]!.eventCreated, false);
    assert.equal(writes.groups.length, 1);
    assert.equal(writes.meetups.length, 0);
    assert.ok(r.log.some((l) => l.includes('saved without a meetup')));
  });

  it('uses the rule-based planner when the agent planner fails, if one is given', async () => {
    const { prisma, writes } = fakePrisma();
    const r = await formGroupsAgentic(prisma, {
      rank: async () => { throw new Error('down'); },
      plan: async () => { throw new Error('down'); },
      fallbackPlan: async (_g, eventId) => goodDraft(eventId),
    });
    assert.equal(r.groups[0]!.chosenBy, 'matcher');
    assert.equal(r.groups[0]!.plannedBy, 'rules');
    assert.equal(r.groups[0]!.eventCreated, true);
    assert.equal(writes.meetups.length, 1);
    assert.ok(r.log.some((l) => l.includes('trying the rule-based planner')));
  });

  it('checks the rule-based draft like any other', async () => {
    const { prisma, writes } = fakePrisma();
    const r = await formGroupsAgentic(prisma, {
      rank: async () => ({ candidateIndex: 0 }),
      plan: async () => { throw new Error('down'); },
      fallbackPlan: async (_g, eventId) => ({ ...goodDraft(eventId), venueId: 'made_up' }),
    });
    assert.equal(r.groups[0]!.eventCreated, false);
    assert.equal(r.groups[0]!.plannedBy, null);
    assert.equal(writes.meetups.length, 0);
  });

  it('rejects a meetup at a place the planner invented', async () => {
    const { prisma, writes } = fakePrisma();
    const r = await formGroupsAgentic(prisma, {
      rank: async () => ({ candidateIndex: 0 }),
      plan: async (_g, eventId) => ({ ...goodDraft(eventId), venueId: 'made_up' }),
    });
    assert.equal(r.groups[0]!.eventCreated, false);
    assert.equal(writes.meetups.length, 0);
  });

  it('only offers cohorts that include the requesting resident', async () => {
    const { prisma, writes } = fakePrisma();
    const r = await formGroupsAgentic(prisma, {
      forMemberId: 'u15',
      rank: async () => ({ candidateIndex: 0 }),
      plan: async (_g, eventId) => goodDraft(eventId),
    });
    assert.ok(r.groups[0]!.memberIds.includes('u15'));
    assert.equal(writes.groups.length, 1);
  });

  it('stores nothing when no cohort includes the requesting resident', async () => {
    const { prisma, writes } = fakePrisma();
    const r = await formGroupsAgentic(prisma, { forMemberId: 'nobody', rank: async () => ({ candidateIndex: 0 }) });
    assert.equal(r.groups.length, 0);
    assert.equal(writes.groups.length, 0);
  });

  it('forms nothing below the 15-person minimum, whatever the model says', async () => {
    const { prisma, writes } = fakePrisma(ids(10).map(user));
    let called = false;
    const r = await formGroupsAgentic(prisma, { rank: async () => { called = true; return { candidateIndex: 0 }; } });
    assert.equal(r.groups.length, 0);
    assert.equal(called, false);
    assert.equal(writes.groups.length, 0);
  });
});
