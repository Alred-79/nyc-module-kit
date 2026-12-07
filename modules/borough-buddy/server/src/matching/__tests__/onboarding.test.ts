import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import { planNewGroups } from '../formGroups';
import { OnboardingRejected, profileFromUser, type MatchableUser } from '../onboarding';

function user(id: string, over: Partial<MatchableUser> & { isDemo?: boolean } = {}) {
  return {
    id,
    ageEligible22To35: true,
    onboardingCompleted: true,
    meetupInviteConsent: true,
    area: 'tompkins_square',
    availability: JSON.stringify([{ day: 'sat', block: 'morning' }, { day: 'sun', block: 'morning' }]),
    preferredGroupSize: 6,
    maxWalkMinutes: 10,
    indoorOutdoor: 'either',
    blockedUserIds: '[]',
    interests: [{ id: 'coffee_walks' }, { id: 'books_reading' }],
    isDemo: false,
    ...over,
  };
}

const rejects = (u: MatchableUser, code: string) =>
  assert.throws(() => profileFromUser(u), (e: unknown) => e instanceof OnboardingRejected && e.code === code);

describe('profileFromUser hard rules', () => {
  it('builds a profile from a completed onboarding', () => {
    const p = profileFromUser(user('u1', { maxWalkMinutes: 15, indoorOutdoor: 'outdoor', preferredGroupSize: 4 }));
    assert.equal(p.maxTravelKm, 1.2);
    assert.equal(p.vibe, 'outdoor');
    assert.equal(p.maxGroupSize, 4);
    assert.deepEqual(p.availability, ['sat-morning', 'sun-morning']);
    assert.equal(p.budgetMax, 0);
  });

  it('requires the adult attestation', () => rejects(user('u', { ageEligible22To35: false }), 'adult_attestation_required'));
  it('requires invite consent', () => rejects(user('u', { meetupInviteConsent: false }), 'not_opted_in'));
  it('requires finished onboarding', () => rejects(user('u', { onboardingCompleted: false }), 'not_opted_in'));
  it('requires a pilot area', () => rejects(user('u', { area: null }), 'no_area'));
  it('requires two interests', () => rejects(user('u', { interests: [{ id: 'coffee_walks' }] }), 'invalid_interests'));
  it('requires a free slot', () => rejects(user('u', { availability: '[]' }), 'no_matchable_time'));
  it('refuses malformed availability', () =>
    rejects(user('u', { availability: '[{"day":"sat","block":"night"}]' }), 'invalid_availability'));

  it('drops self-blocks and keeps the rest', () => {
    assert.deepEqual(profileFromUser(user('u', { blockedUserIds: '["u","x","x"]' })).blocked, ['x']);
  });

  it('refuses unknown accessibility needs', () => {
    assert.throws(() => profileFromUser(user('u'), { accessibilityNeeds: ['jetpack'] }), OnboardingRejected);
  });
});

const ids = (n: number) => Array.from({ length: n }, (_, i) => `u${String(i).padStart(2, '0')}`);

describe('planNewGroups', () => {
  it('waits for 15 eligible people', () => {
    const r = planNewGroups({ users: ids(14).map((id) => user(id)), existingGroups: [], places: [{ id: 'p', supports: [] }] });
    assert.equal(r.groups.length, 0);
    assert.ok(r.log.includes('14 of 15 opted in, no group yet'));
  });

  it('counts only eligible people toward the pool', () => {
    const users = [...ids(14).map((id) => user(id)), user('kid', { ageEligible22To35: false })];
    const r = planNewGroups({ users, existingGroups: [], places: [{ id: 'p', supports: [] }] });
    assert.equal(r.groups.length, 0);
    assert.ok(r.log.includes('skipped 1: adult_attestation_required'));
  });

  it('forms groups once the pool is big enough', () => {
    const r = planNewGroups({ users: ids(16).map((id) => user(id)), existingGroups: [], places: [{ id: 'p', supports: [] }] });
    assert.ok(r.groups.length >= 2);
    assert.deepEqual(r.groups[0]!.placeIds, ['p']);
  });

  it('logs the demo exemption and only for an all-demo pool', () => {
    const demo = ids(5).map((id) => user(id, { isDemo: true }));
    const places = [{ id: 'p', supports: [] }];
    const off = planNewGroups({ users: demo, existingGroups: [], places });
    assert.equal(off.groups.length, 0);
    const on = planNewGroups({ users: demo, existingGroups: [], places, allowDemoExemption: true });
    assert.equal(on.groups.length, 1);
    assert.ok(on.log.some((l) => l.includes('exempt from the 15-person rule')));
    const mixed = planNewGroups({ users: [...demo, user('real')], existingGroups: [], places, allowDemoExemption: true });
    assert.equal(mixed.groups.length, 0);
  });

  it('lets past groupmates join a fresh mix but does not recreate their old group', () => {
    const four = ids(4);
    const places = [{ id: 'p', supports: [] }];
    const oldOnly = planNewGroups({
      users: four.map((id) => user(id)),
      existingGroups: [four],
      places,
      minOptedIn: 4,
    });
    assert.equal(oldOnly.groups.length, 0);

    const mixed = planNewGroups({
      users: [...four.map((id) => user(id)), user('u04')],
      existingGroups: [four],
      places,
      minOptedIn: 5,
    });
    assert.equal(mixed.groups.length, 1);
    assert.equal(mixed.groups[0]!.memberIds.length, 5);
    assert.ok(four.every((id) => mixed.groups[0]!.memberIds.includes(id)));
  });

  it('treats accessibility needs as hard venue requirements', () => {
    const users = ids(15).map((id) => user(id));
    const extras = { u00: { accessibilityNeeds: ['step-free'] } };
    const none = planNewGroups({ users, existingGroups: [], places: [{ id: 'p', supports: [] }], extras });
    assert.ok(none.groups.every((g) => !g.memberIds.includes('u00')));
    const ok = planNewGroups({
      users, existingGroups: [], extras,
      places: [{ id: 'p', supports: [] }, { id: 'ramp', supports: ['step-free'] }],
    });
    const g = ok.groups.find((x) => x.memberIds.includes('u00'))!;
    assert.deepEqual(g.placeIds, ['ramp']);
    assert.deepEqual(g.accessibilityNeeds, ['step-free']);
  });

  it('leaks no private fields in the result or the log', () => {
    const users = ids(15).map((id) => user(id, { blockedUserIds: id === 'u00' ? '["zz-secret"]' : '[]' }));
    const r = planNewGroups({ users, existingGroups: [], places: [{ id: 'p', supports: [] }] });
    const text = JSON.stringify(r);
    assert.ok(!/home|zz-secret|maxTravel|-73\.9815/.test(text));
  });
});
