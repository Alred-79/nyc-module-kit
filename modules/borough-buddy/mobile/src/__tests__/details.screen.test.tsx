import { fireEvent, screen } from 'expo-router/testing-library';

import { MEETUP_IDS, userIdFor } from '@/api/mockData';
import { renderApp, resetMockBackend, signInDemo } from '@/testing/renderApp';

beforeEach(resetMockBackend);

it('opens the meetup from Home, records an explicit RSVP, and shows the public venue', async () => {
  const { api } = await signInDemo(userIdFor('maya'));
  await renderApp('/');
  const id = MEETUP_IDS.coffeeWalk;
  await fireEvent.press(await screen.findByTestId('meetup-' + id + '-details'));
  expect(await screen.findByText('Conversation starters')).toBeOnTheScreen();
  expect((await api.getMeetupById(id)).userRsvpStatus).toBe('pending');

  await fireEvent.press(screen.getByRole('button', { name: 'Accept' }));
  expect(await screen.findByText('You’re going')).toBeOnTheScreen();
  expect((await api.getMeetupById(id)).userRsvpStatus).toBe('accepted');

  await fireEvent.press(screen.getByRole('link', { name: /Venue: Tompkins Square Park/ }));
  expect(await screen.findByText('Tompkins Square Park', { exact: true })).toBeOnTheScreen();
  expect(screen.getByText('Free · Outdoors')).toBeOnTheScreen();
});

it('shows an unavailable meetup when the signed-in resident is outside its group', async () => {
  await signInDemo(userIdFor('kenji'));
  await renderApp('/events/' + MEETUP_IDS.coffeeWalk);
  expect(await screen.findByText('Meetup unavailable')).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: 'Accept' })).toBeNull();
});
