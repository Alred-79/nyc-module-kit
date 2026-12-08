import type { CandidateGroup } from './types';

/**
 * Build an allowlisted model payload from deterministic, already-valid cohorts.
 * IDs and any personal fields are deliberately omitted.
 */
export function buildAgenticContext(candidates: CandidateGroup[], now = new Date()) {
  return {
    candidates: candidates.map((candidate, index) => ({
      candidateIndex: index,
      memberCount: candidate.memberIds.length,
      sharedInterests: candidate.activityTags,
      sharedTimeBlocks: candidate.timeSlots,
      coarseMeetingArea: candidate.meetingArea,
      compatibilityScores: candidate.scores,
      sharedAccessibilityNeeds: candidate.accessibilityNeeds,
    })),
    nowIso: now.toISOString(),
    timezone: 'America/New_York',
  };
}
