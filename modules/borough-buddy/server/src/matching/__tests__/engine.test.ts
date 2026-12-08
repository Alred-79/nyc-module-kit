import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, it } from 'node:test';

import {
  findCandidateGroups,
  groupViolation,
  stableHash,
  unmatched,
  WEIGHTS,
} from '../engine';
import type { MatchProfile, Slot } from '../types';

const HOME = { lat: 40.7265, lon: -73.9815 };

function person(id: string, over: Partial<MatchProfile> = {}): MatchProfile {
  return {
    id,
    adult: true,
    optedIn: true,
    home: HOME,
    maxTravelKm: 0.8,
    interests: ['coffee_walks', 'books_reading'],
    availability: ['sat-morning', 'sun-morning'],
    vibe: 'any',
    budgetMax: 0,
    accessibility: [],
    maxGroupSize: 6,
    blocked: [],
    ...over,
  };
}

const five = () => ['a', 'b', 'c', 'd', 'e'].map((id) => person(id));

describe('weights', () => {
  it('match the agreed split and sum to 100', () => {
    assert.deepEqual(WEIGHTS, { proximity: 35, interests: 25, availability: 25, social: 10, budget: 5 });
    assert.equal(Object.values(WEIGHTS).reduce((a, b) => a + b, 0), 100);
  });

  it('give a perfect group 100', () => {
    const [g] = findCandidateGroups(five());
    assert.equal(g!.scores.total, 100);
    assert.equal(g!.memberIds.length, 5);
  });
});

describe('hard rules', () => {
  it('keeps groups between 4 and 6', () => {
    assert.equal(findCandidateGroups(five().slice(0, 3)).length, 0);
    const many = Array.from({ length: 14 }, (_, i) => person(`p${String(i).padStart(2, '0')}`));
    for (const g of findCandidateGroups(many)) {
      assert.ok(g.memberIds.length >= 4 && g.memberIds.length <= 6);
    }
  });

  it('drops minors, people not opted in and suspended people', () => {
    const people = [
      ...five().slice(0, 3),
      person('kid', { adult: false }),
      person('out', { optedIn: false }),
      person('sus', { suspended: true }),
    ];
    assert.equal(findCandidateGroups(people).length, 0);
    assert.equal(unmatched(people, []).kid, 'not an attested adult');
  });

  it('honours blocks in both directions', () => {
    const people = [...five().slice(0, 3), person('d', { blocked: ['a'] }), person('e')];
    const groups = findCandidateGroups(people);
    for (const g of groups) assert.ok(!(g.memberIds.includes('a') && g.memberIds.includes('d')));
    assert.equal(groupViolation([person('a', { blocked: ['b'] }), person('b'), person('c'), person('d')]),
      'a member has blocked another');
  });

  it('needs a shared time slot', () => {
    const people = five().map((p, i) => ({ ...p, availability: [i < 2 ? 'mon-evening' : 'tue-evening'] as Slot[] }));
    assert.equal(findCandidateGroups(people).length, 0);
  });

  it('respects each walking limit from the home point', () => {
    const far = { lat: HOME.lat + 0.03, lon: HOME.lon }; // ~3.3 km away
    const people = [...five().slice(0, 4), person('far', { home: far, maxTravelKm: 0.4 })];
    const [g] = findCandidateGroups(people);
    assert.deepEqual(g!.memberIds, ['a', 'b', 'c', 'd']);
  });

  it('keeps members in one building when buildings are known', () => {
    const people = five().map((p, i) => ({ ...p, buildingId: i < 3 ? 'b1' : 'b2' }));
    assert.equal(findCandidateGroups(people).length, 0);
  });

  it('never exceeds a member’s own group-size limit', () => {
    const people = [...five(), person('f', { maxGroupSize: 4 })];
    for (const g of findCandidateGroups(people)) {
      if (g.memberIds.includes('f')) assert.equal(g.memberIds.length, 4);
    }
  });

  it('never re-pairs forbidden pairs', () => {
    const people = [...five(), person('f'), person('g'), person('h')];
    const forbiddenPairs: [string, string][] = [['a', 'b'], ['c', 'd']];
    const groups = findCandidateGroups(people, { forbiddenPairs });
    assert.ok(groups.length > 0);
    for (const g of groups) {
      assert.equal(groupViolation(people.filter((p) => g.memberIds.includes(p.id)), forbiddenPairs), null);
    }
  });
});

describe('privacy', () => {
  it('outputs no home points, full schedules or blocks', () => {
    const people = five().map((p, i) => ({ ...p, availability: ['sat-morning', i ? 'sun-evening' : 'mon-morning'] as Slot[] }));
    const [g] = findCandidateGroups(people);
    const text = JSON.stringify(g);
    assert.ok(!/home|blocked|maxTravel/.test(text));
    assert.ok(!text.includes(String(HOME.lon)));
    assert.deepEqual(g!.timeSlots, ['sat-morning']); // only the shared slot
  });
});

describe('scale', () => {
  it('handles 120 residents deterministically with no one in two groups', () => {
    const tags = ['coffee_walks', 'books_reading', 'board_games', 'photography', 'live_music', 'food_cooking'];
    const slots: Slot[] = ['sat-morning', 'sat-afternoon', 'sun-morning', 'wed-evening', 'thu-evening'];
    let seed = 42;
    const rand = () => ((seed = (seed * 1103515245 + 12345) % 2 ** 31) / 2 ** 31);
    const people = Array.from({ length: 120 }, (_, i) =>
      person(`r${String(i).padStart(3, '0')}`, {
        home: { lat: 40.724 + rand() * 0.008, lon: -73.992 + rand() * 0.014 },
        interests: tags.filter(() => rand() < 0.45).concat('coffee_walks'),
        availability: slots.filter(() => rand() < 0.5).concat('sat-morning') as Slot[],
        vibe: ['indoor', 'outdoor', 'any'][i % 3]!,
      }),
    );
    const a = findCandidateGroups(people);
    const b = findCandidateGroups([...people].reverse());
    assert.deepEqual(a, b);
    const seen = a.flatMap((g) => g.memberIds);
    assert.equal(new Set(seen).size, seen.length);
    assert.ok(a.length >= 15, `expected many groups, got ${a.length}`);
  });
});

describe('parity with matching.py', () => {
  it('hashes candidate ids the same way', () => {
    assert.equal(stableHash('a,b,c,d'), 'db418acfa970');
    assert.equal(stableHash('u1,u2,u3,u4,u5'), '1fc8831bcd5a');
  });

  it('forms the same groups with the same scores on a shared fixture', () => {
    type Py = Record<string, any>;
    const fixture = JSON.parse(readFileSync(join(__dirname, 'fixtures', 'python-parity.json'), 'utf8')) as {
      residents: Py[];
      groups: Py[];
    };
    const residents: MatchProfile[] = fixture.residents.map((r) => ({
      id: r.id,
      adult: r.age >= 18,
      optedIn: r.opted_in,
      suspended: r.suspended,
      home: r.home,
      maxTravelKm: r.max_travel_km,
      interests: r.interests,
      availability: r.availability,
      vibe: r.vibe,
      budgetMax: r.budget_max,
      accessibility: [],
      maxGroupSize: r.max_group_size,
      blocked: r.blocked,
      buildingId: r.building_id,
    }));
    const groups = findCandidateGroups(residents);
    assert.deepEqual(
      groups.map((g) => [g.candidateId, g.memberIds, g.scores.total, g.timeSlots, g.activityTags, g.meetingArea]),
      fixture.groups.map((g) => [g.candidate_id, g.member_ids, g.scores.total, g.time_slots, g.activity_tags, g.meeting_area]),
    );
  });
});

describe('seedFirst', () => {
  it("builds the requesting person's group first, so they are not the one left out", () => {
    // Five identical people, groups capped at 4: one person must sit out.
    const people = ['a', 'b', 'c', 'd', 'e'].map((id) => person(id, { maxGroupSize: 4 }));
    const inAGroup = (groups: ReturnType<typeof findCandidateGroups>, id: string) =>
      groups.some((g) => g.memberIds.includes(id));
    const plain = findCandidateGroups(people);
    const seeded = findCandidateGroups(people, { seedFirst: 'e' });
    assert.equal(plain.length, 1);
    assert.equal(inAGroup(plain, 'e'), false);
    assert.equal(seeded.length, 1);
    assert.equal(inAGroup(seeded, 'e'), true);
    assert.equal(seeded[0]!.memberIds.length, 4);
  });
});
