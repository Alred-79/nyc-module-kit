import { zodResolver } from '@hookform/resolvers/zod';
import { Controller, useForm } from 'react-hook-form';
import { StyleSheet, View } from 'react-native';
import type { z } from 'zod';

import { personalizationQuestions, type UserProfile } from '@/api/contracts';
import { TextField } from '@/components';
import { aboutYouStepSchema } from '@/onboarding/steps';
import { EditableSection, usePersonalizationSave } from '@/profile/EditableSection';
import { spacing } from '@/theme/tokens';

interface PersonalizationSectionProps {
  profile: UserProfile;
}

function summary(profile: UserProfile): string {
  const answers = [
    profile.currentHobbies,
    profile.dreamActivity,
    profile.idealCompanions,
    profile.additionalContext,
  ].filter(Boolean);
  return answers.length > 0 ? answers.slice(0, 2).join(' · ') : 'Not set';
}

export function PersonalizationSection({ profile }: PersonalizationSectionProps) {
  const section = usePersonalizationSave();
  const { control, handleSubmit, reset, formState } = useForm<
    z.input<typeof aboutYouStepSchema>,
    unknown,
    z.output<typeof aboutYouStepSchema>
  >({
    resolver: zodResolver(aboutYouStepSchema),
    defaultValues: {
      currentHobbies: profile.currentHobbies,
      dreamActivity: profile.dreamActivity,
      idealCompanions: profile.idealCompanions,
      additionalContext: profile.additionalContext,
    },
  });

  return (
    <EditableSection
      title="In your own words"
      summary={summary(profile)}
      privacyLabel="Private — used only to find better matches"
      editing={section.editing}
      saving={section.saving}
      error={section.error}
      onEdit={() => {
        reset({
          currentHobbies: profile.currentHobbies,
          dreamActivity: profile.dreamActivity,
          idealCompanions: profile.idealCompanions,
          additionalContext: profile.additionalContext,
        });
        section.startEditing();
      }}
      onCancel={section.cancel}
      onSave={handleSubmit(section.save)}
      testID="profile-personalization"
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
              errorText={formState.errors.currentHobbies?.message}
              testID="profile-personalization-currentHobbies"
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
              errorText={formState.errors.dreamActivity?.message}
              testID="profile-personalization-dreamActivity"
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
              errorText={formState.errors.idealCompanions?.message}
              testID="profile-personalization-idealCompanions"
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
              testID="profile-personalization-additionalContext"
            />
          )}
        />
      </View>
    </EditableSection>
  );
}

const styles = StyleSheet.create({
  fields: {
    gap: spacing.lg,
  },
});
