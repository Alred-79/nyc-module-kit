import { useLocalSearchParams } from 'expo-router';

import { venueTypeLabels } from '@/api/contracts';
import { userMessageFor } from '@/api/errors';
import { useVenue } from '@/api/queries';
import { AppText, Card, ErrorState, LoadingState, Screen } from '@/components';
import { singleParam } from '@/navigation/routes';

export default function VenueDetailsRoute() {
  const id = singleParam(useLocalSearchParams<{ id: string }>().id);
  const query = useVenue(id);
  const venue = query.data;

  return (
    <Screen edges={['left', 'right', 'bottom']} testID="venue-details">
      {id && query.isPending ? <LoadingState message="Loading venue…" /> : null}
      {!id || query.isError ? (
        <ErrorState
          title="Venue unavailable"
          message={id ? userMessageFor(query.error) : 'Choose a venue from a meetup.'}
          onRetry={id ? () => query.refetch() : undefined}
        />
      ) : null}
      {venue ? (
        <Card>
          <AppText variant="title" accessibilityRole="header">
            {venue.name}
          </AppText>
          <AppText>
            {venueTypeLabels[venue.type]} · {venue.neighborhoodLabel}
          </AppText>
          <AppText>Free · {venue.isIndoor ? 'Indoors' : 'Outdoors'}</AppText>
          <AppText>About {venue.approxWalkMinutes} minutes on foot</AppText>
          <AppText variant="bodyStrong">Accessibility</AppText>
          <AppText tone="muted">
            {venue.accessibilityNote ?? 'Accessibility details are unavailable.'}
          </AppText>
        </Card>
      ) : null}
    </Screen>
  );
}
