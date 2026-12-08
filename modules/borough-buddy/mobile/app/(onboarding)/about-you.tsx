import { zodResolver } from '@hookform/resolvers/zod';
import { Controller, useForm } from 'react-hook-form';
import { StyleSheet, View } from 'react-native';
import type { z } from 'zod';

import { personalizationQuestions } from '@/api/contracts';
import { TextField } from '@/components';
import { useOnboardingStep } from '@/onboarding/OnboardingContext';
import { OnboardingFrame } from '@/onboarding/OnboardingFrame';
import { aboutYouStepSchema } from '@/onboarding/steps';
import { spacing } from '@/theme/tokens';

type Input = z.input<typeof aboutYouStepSchema>;
type Output = z.output<typeof aboutYouStepSchema>;

export default function AboutYouStep() {
  const { profile, save, saving, error } = useOnboardingStep('about-you');
  const { control, handleSubmit, formState } = useForm<Input, unknown, Output>({
    resolver: zodResolver(aboutYouStepSchema),
    defaultValues: {
      currentHobbies: profile.currentHobbies,
      dreamActivity: profile.dreamActivity,
      idealCompanions: profile.idealCompanions,
      additionalContext: profile.additionalContext,
    },
  });

  return (
    <OnboardingFrame
      step="about-you"
      title="Tell us a little more"
      subtitle="In your own words. These answers are private and help us find better matches."
      onContinue={handleSubmit(save)}
      saving={saving}
      error={error}
    >
      <View style={styles.fields}>
        <Controller
          control={control}
          name="currentHobbies"
          render={({ field }) => (
            <TextField
              label={personalizationQuestions.currentHobbies}
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              multiline
              numberOfLines={4}
              maxLength={500}
              placeholder="A sentence or two is plenty."
              errorText={formState.errors.currentHobbies?.message}
              testID="personalization-currentHobbies"
            />
          )}
        />
        <Controller
          control={control}
          name="dreamActivity"
          render={({ field }) => (
            <TextField
              label={personalizationQuestions.dreamActivity}
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              multiline
              numberOfLines={4}
              maxLength={500}
              placeholder="Something you haven’t tried yet."
              errorText={formState.errors.dreamActivity?.message}
              testID="personalization-dreamActivity"
            />
          )}
        />
        <Controller
          control={control}
          name="idealCompanions"
          render={({ field }) => (
            <TextField
              label={personalizationQuestions.idealCompanions}
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              multiline
              numberOfLines={4}
              maxLength={500}
              placeholder="What makes a group feel comfortable to you?"
              errorText={formState.errors.idealCompanions?.message}
              testID="personalization-idealCompanions"
            />
          )}
        />
        <Controller
          control={control}
          name="additionalContext"
          render={({ field }) => (
            <TextField
              label={personalizationQuestions.additionalContext}
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              multiline
              numberOfLines={4}
              maxLength={500}
              helperText="Optional."
              placeholder="Anything else we should know?"
              testID="personalization-additionalContext"
            />
          )}
        />
      </View>
    </OnboardingFrame>
  );
}

const styles = StyleSheet.create({
  fields: {
    gap: spacing.lg,
  },
});
