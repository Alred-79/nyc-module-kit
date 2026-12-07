import { useLocalSearchParams, useRouter } from 'expo-router';

import { userMessageFor } from '@/api/errors';
import { useMeetup, useRespondToMeetup } from '@/api/queries';
import { AppText, Card, ErrorState, LoadingState, MeetupCard, Screen } from '@/components';
import { routes, singleParam } from '@/navigation/routes';

export default function EventDetailsRoute() {
  const id = singleParam(useLocalSearchParams<{ id: string }>().id);
  const router = useRouter();
  const query = useMeetup(id);
  const response = useRespondToMeetup();
  const meetup = query.data;
  const actionable =
    !query.isError &&
    meetup?.userRsvpStatus === 'pending' &&
    (meetup.status === 'proposed' || meetup.status === 'confirmed') &&
    Date.parse(meetup.startsAtIso) > query.dataUpdatedAt;

  return (
    <Screen edges={['left', 'right', 'bottom']} testID="event-details">
      {id && query.isPending ? <LoadingState message="Loading meetup…" /> : null}
      {!id || query.isError ? (
        <ErrorState
          title="Meetup unavailable"
          message={id ? userMessageFor(query.error) : 'Choose a meetup from Home.'}
          onRetry={id ? () => query.refetch() : undefined}
        />
      ) : null}
      {meetup ? (
        <>
          <MeetupCard
            meetup={meetup}
            onOpenVenue={() => router.push(routes.venue(meetup.venue.id))}
            onAccept={
              actionable ? () => response.mutate({ meetupId: id, decision: 'accepted' }) : undefined
            }
            onDecline={
              actionable ? () => response.mutate({ meetupId: id, decision: 'declined' }) : undefined
            }
            respondingDecision={response.isPending ? response.variables.decision : null}
            errorMessage={response.isError ? userMessageFor(response.error) : undefined}
          />
          {meetup.icebreakers.length > 0 ? (
            <Card>
              <AppText variant="heading" accessibilityRole="header">
                Conversation starters
              </AppText>
              {[...new Set(meetup.icebreakers)].map((prompt) => (
                <AppText key={prompt}>{prompt}</AppText>
              ))}
            </Card>
          ) : null}
        </>
      ) : null}
    </Screen>
  );
}
