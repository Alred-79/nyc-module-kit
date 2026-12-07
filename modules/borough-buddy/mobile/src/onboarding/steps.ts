import { z } from 'zod';

import {
  AvailabilitySlotSchema,
  GroupSizeSchema,
  IndoorOutdoorPrefSchema,
  InterestTagSchema,
  MIN_INTERESTS,
  NeighborhoodAreaSchema,
  PersonalizationFieldsSchema,
  UpdateProfileInputSchema,
  WalkMinutesSchema,
  type UserProfile,
} from '@/api/contracts';

export const ONBOARDING_STEPS = [
  'identity',
  'neighborhood',
  'interests',
  'about-you',
  'availability',
  'group-size',
  'walking-distance',
  'environment',
  'consent',
] as const;
export type OnboardingStep = (typeof ONBOARDING_STEPS)[number];

export const stepHrefs = {
  identity: '/identity',
  neighborhood: '/neighborhood',
  interests: '/interests',
  'about-you': '/about-you',
  availability: '/availability',
  'group-size': '/group-size',
  'walking-distance': '/walking-distance',
  environment: '/environment',
  consent: '/consent',
} as const satisfies Record<OnboardingStep, string>;

export function isOnboardingStep(value: unknown): value is OnboardingStep {
  return typeof value === 'string' && (ONBOARDING_STEPS as readonly string[]).includes(value);
}

export function stepIndex(step: OnboardingStep): number {
  return ONBOARDING_STEPS.indexOf(step);
}

export function nextStep(step: OnboardingStep): OnboardingStep | null {
  return ONBOARDING_STEPS[stepIndex(step) + 1] ?? null;
}

export function previousStep(step: OnboardingStep): OnboardingStep | null {
  return ONBOARDING_STEPS[stepIndex(step) - 1] ?? null;
}

// ---------- Per-step form schemas (built from the shared contract field schemas) ----------

const mustBeTrue = (message: string) => z.boolean().refine((value) => value, { message });

export const identityStepSchema = z.object({
  firstName: UpdateProfileInputSchema.shape.firstName.unwrap().min(1, 'Enter your first name.'),
  ageEligible22To35: mustBeTrue('Borough Buddy’s pilot is for people aged 22 to 35.'),
});

export const neighborhoodStepSchema = z.object({
  area: z.enum(NeighborhoodAreaSchema.options, { error: 'Pick the area closest to you.' }),
});

export const interestsStepSchema = z.object({
  interests: z
    .array(InterestTagSchema)
    .min(MIN_INTERESTS, `Pick at least ${MIN_INTERESTS} interests.`)
    .max(InterestTagSchema.options.length),
});

export const aboutYouStepSchema = z.object({
  currentHobbies: PersonalizationFieldsSchema.shape.currentHobbies.min(
    1,
    'Share at least one hobby you enjoy right now.',
  ),
  dreamActivity: PersonalizationFieldsSchema.shape.dreamActivity.min(
    1,
    'Tell us about one activity you’d love to try.',
  ),
  idealCompanions: PersonalizationFieldsSchema.shape.idealCompanions.min(
    1,
    'Tell us what kind of person you’d blend with.',
  ),
  additionalContext: PersonalizationFieldsSchema.shape.additionalContext,
});

export const availabilityStepSchema = z.object({
  availability: z
    .array(AvailabilitySlotSchema)
    .min(1, 'Pick at least one time that usually works for you.'),
});

export const groupSizeStepSchema = z.object({ preferredGroupSize: GroupSizeSchema });
export const walkingDistanceStepSchema = z.object({ maxWalkMinutes: WalkMinutesSchema });
export const environmentStepSchema = z.object({ indoorOutdoor: IndoorOutdoorPrefSchema });

export const consentStepSchema = z.object({
  meetupInviteConsent: mustBeTrue('You need to opt in before we can suggest any meetups.'),
  notificationsEnabled: z.boolean(),
});

// ---------- Resume logic ----------

/** Steps whose answers are required to finish; the rest have sensible defaults. */
const requiredStepIsComplete: Partial<Record<OnboardingStep, (p: UserProfile) => boolean>> = {
  identity: (p) => p.firstName.length > 0 && p.ageEligible22To35,
  neighborhood: (p) => p.area !== null,
  interests: (p) => p.interests.length >= MIN_INTERESTS,
  'about-you': (p) =>
    p.currentHobbies.length > 0 && p.dreamActivity.length > 0 && p.idealCompanions.length > 0,
  availability: (p) => p.availability.length > 0,
};

export function firstIncompleteStep(profile: UserProfile): OnboardingStep | null {
  return ONBOARDING_STEPS.find((step) => requiredStepIsComplete[step]?.(profile) === false) ?? null;
}

/**
 * Where to continue after a reload: the step after the last one saved, but never past a
 * required step that is still missing (e.g. data reset or edited elsewhere).
 */
export function resumeStep(profile: UserProfile, lastSaved: OnboardingStep | null): OnboardingStep {
  const afterSaved = lastSaved ? (nextStep(lastSaved) ?? lastSaved) : ONBOARDING_STEPS[0];
  const missing = firstIncompleteStep(profile);
  if (missing && stepIndex(missing) < stepIndex(afterSaved)) return missing;
  return afterSaved;
}
