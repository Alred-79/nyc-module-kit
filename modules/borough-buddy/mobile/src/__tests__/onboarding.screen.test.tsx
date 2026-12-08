import { fireEvent, screen } from 'expo-router/testing-library';

import { renderApp, resetMockBackend, signUpNewUser, simulateReload } from '@/testing/renderApp';

beforeEach(resetMockBackend);

const pressContinue = () => fireEvent.press(screen.getByTestId('onboarding-continue'));

describe('onboarding screens', () => {
  it('validates each required answer, then lands on Home after Finish', async () => {
    const { api } = await signUpNewUser('new.neighbor@example.com');
    await renderApp('/');

    // 1. Identity
    await screen.findByTestId('onboarding-identity');
    await pressContinue();
    expect(await screen.findByText('Enter your first name.')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByTestId('onboarding-first-name'), 'Ana');
    await pressContinue();
    expect(await screen.findByText(/pilot is for people aged 22 to 35/)).toBeOnTheScreen();
    await fireEvent(screen.getByTestId('onboarding-age-eligible'), 'valueChange', true);
    await pressContinue();

    // 2. Neighborhood
    await screen.findByTestId('onboarding-neighborhood');
    await pressContinue();
    expect(await screen.findByText('Pick the area closest to you.')).toBeOnTheScreen();
    await fireEvent.press(screen.getByTestId('area-college_avenue'));
    await pressContinue();

    // 3. Interests
    await screen.findByTestId('onboarding-interests');
    await fireEvent.press(screen.getByTestId('interest-board_games'));
    await pressContinue();
    expect(await screen.findByText('Pick at least 2 interests.')).toBeOnTheScreen();
    await fireEvent.press(screen.getByTestId('interest-photography'));
    await pressContinue();

    // 4. About you (new step)
    await screen.findByTestId('onboarding-about-you');
    await pressContinue();
    expect(
      await screen.findByText('Share at least one hobby you enjoy right now.'),
    ).toBeOnTheScreen();
    await fireEvent.changeText(
      screen.getByTestId('personalization-currentHobbies'),
      'Reading and hiking',
    );
    await pressContinue();
    expect(
      await screen.findByText('Tell us about one activity you\u2019d love to try.'),
    ).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByTestId('personalization-dreamActivity'), 'Skydiving');
    await pressContinue();
    expect(
      await screen.findByText('Tell us what kind of person you\u2019d blend with.'),
    ).toBeOnTheScreen();
    await fireEvent.changeText(
      screen.getByTestId('personalization-idealCompanions'),
      'Kind and adventurous people',
    );
    await pressContinue();

    // 5. Availability
    await screen.findByTestId('onboarding-availability');
    await pressContinue();
    expect(
      await screen.findByText('Pick at least one time that usually works for you.'),
    ).toBeOnTheScreen();
    await fireEvent.press(screen.getByTestId('slot-sat-morning'));
    await pressContinue();

    // 6–8. Defaults are fine
    await screen.findByTestId('onboarding-group-size');
    await pressContinue();
    await screen.findByTestId('onboarding-walking-distance');
    await pressContinue();
    await screen.findByTestId('onboarding-environment');
    await pressContinue();

    // 9. Consent is never assumed
    await screen.findByTestId('onboarding-consent');
    await pressContinue();
    expect(
      await screen.findByText('You need to opt in before we can suggest any meetups.'),
    ).toBeOnTheScreen();
    expect((await api.getMe()).onboardingCompleted).toBe(false);
    await fireEvent(screen.getByTestId('onboarding-invite-consent'), 'valueChange', true);
    await pressContinue();

    expect(await screen.findByTestId('home-screen')).toBeOnTheScreen();
    expect(await screen.findByText('Not enough people nearby yet')).toBeOnTheScreen();
    expect(await api.getMe()).toMatchObject({
      firstName: 'Ana',
      area: 'college_avenue',
      interests: ['board_games', 'photography'],
      availability: [{ day: 'sat', block: 'morning' }],
      currentHobbies: 'Reading and hiking',
      dreamActivity: 'Skydiving',
      idealCompanions: 'Kind and adventurous people',
      meetupInviteConsent: true,
      onboardingCompleted: true,
    });

    // After a reload the user goes straight to the app, not back into onboarding.
    await simulateReload();
    await renderApp('/');
    expect(await screen.findByTestId('home-screen')).toBeOnTheScreen();
    expect(screen.queryByTestId('onboarding-identity')).toBeNull();
  }, 30_000);

  it('resumes at the next unanswered step after a reload', async () => {
    await signUpNewUser('resume@example.com');
    await renderApp('/');

    await screen.findByTestId('onboarding-identity');
    await fireEvent.changeText(screen.getByTestId('onboarding-first-name'), 'Ana');
    await fireEvent(screen.getByTestId('onboarding-age-eligible'), 'valueChange', true);
    await pressContinue();
    await screen.findByTestId('onboarding-neighborhood');

    await simulateReload();
    await renderApp('/');
    expect(await screen.findByTestId('onboarding-neighborhood')).toBeOnTheScreen();
  });
});
