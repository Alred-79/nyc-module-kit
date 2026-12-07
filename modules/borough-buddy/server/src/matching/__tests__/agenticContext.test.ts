import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import { buildAgenticContext } from '../agenticContext';
import type { CandidateGroup } from '../types';

describe('buildAgenticContext', () => {
  it('sends only aggregate candidate facts to the model', () => {
    const candidate = {
      candidateId: 'candidate-private-id',
      memberIds: ['resident-secret-id-1', 'resident-secret-id-2', 'resident-secret-id-3', 'resident-secret-id-4'],
      activityTags: ['coffee_walks'],
      timeSlots: ['sat-morning'],
      scores: { proximity: 30, interests: 25, availability: 25, social: 10, budget: 5, total: 95 },
      budgetMax: 0,
      meetingArea: { lat: 40.725, lon: -73.98 },
      accessibilityNeeds: ['step-free'],
      // Extra private fields must not leak even if attached to the input object.
      names: ['Private Name'],
      individualAvailability: ['wed-evening'],
      freeText: 'Private resident note',
    } as unknown as CandidateGroup;

    const context = buildAgenticContext([candidate], new Date('2026-12-07T12:00:00Z'));
    const serialized = JSON.stringify(context);

    assert.deepEqual(context.candidates[0], {
      candidateIndex: 0,
      memberCount: 4,
      sharedInterests: ['coffee_walks'],
      sharedTimeBlocks: ['sat-morning'],
      coarseMeetingArea: { lat: 40.725, lon: -73.98 },
      compatibilityScores: { proximity: 30, interests: 25, availability: 25, social: 10, budget: 5, total: 95 },
      sharedAccessibilityNeeds: ['step-free'],
    });
    for (const privateValue of ['candidate-private-id', 'resident-secret-id', 'Private Name', 'wed-evening', 'Private resident note']) {
      assert.ok(!serialized.includes(privateValue), `unexpected private value: ${privateValue}`);
    }
  });
});
