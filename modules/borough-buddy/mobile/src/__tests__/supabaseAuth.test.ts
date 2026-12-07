import { createSupabaseAuthAdapter } from '@/api/supabaseAuth';
import { parseEnv } from '@/config/env';

const url = 'https://fixture.supabase.co';
const key = 'sb_publishable_fixture';
const redirectUrl = 'boroughbuddy://auth/callback';
const user = { id: 'e1ecde6f-4cc4-419d-9af2-57f8c6278000', email: 'resident@example.test' };

function response(status: number, body?: object): Response {
  return { ok: status < 400, status, json: async () => body } as Response;
}

afterEach(() => jest.restoreAllMocks());

test('requests and verifies a code, restores the session, and signs out', async () => {
  const fetch = jest
    .spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(response(200, {}))
    .mockResolvedValueOnce(response(200, { access_token: 'fixture-jwt', user }))
    .mockResolvedValueOnce(response(200, user))
    .mockResolvedValueOnce(response(204));
  const adapter = createSupabaseAuthAdapter(url, key, redirectUrl);

  await expect(adapter.startEmailSignIn(' Resident@Example.Test ')).resolves.toEqual({
    codeRequired: true,
  });
  const session = await adapter.verifyEmailCode(user.email, '123456');
  expect(session).toEqual({ accessToken: 'fixture-jwt', userId: user.id, email: user.email });
  await expect(adapter.restoreSession(session.accessToken)).resolves.toEqual(session);
  await adapter.signOut(session);
  expect(fetch).toHaveBeenNthCalledWith(
    1,
    `${url}/auth/v1/otp`,
    expect.objectContaining({
      body: JSON.stringify({ email: user.email, create_user: true }),
      headers: expect.objectContaining({ apikey: key }),
    }),
  );
  expect(fetch).toHaveBeenNthCalledWith(
    2,
    `${url}/auth/v1/verify`,
    expect.objectContaining({
      body: JSON.stringify({ email: user.email, token: '123456', type: 'email' }),
    }),
  );
  expect(fetch).toHaveBeenNthCalledWith(
    3,
    `${url}/auth/v1/user`,
    expect.objectContaining({
      headers: expect.objectContaining({ Authorization: 'Bearer fixture-jwt' }),
    }),
  );
  expect(fetch).toHaveBeenNthCalledWith(
    4,
    `${url}/auth/v1/logout`,
    expect.objectContaining({ method: 'POST' }),
  );
});

test('expired sessions are cleared and private keys are rejected in Expo configuration', async () => {
  jest.spyOn(globalThis, 'fetch').mockResolvedValue(response(401));
  await expect(
    createSupabaseAuthAdapter(url, key, redirectUrl).restoreSession('expired'),
  ).resolves.toBeNull();
  expect(() =>
    parseEnv({
      EXPO_PUBLIC_SUPABASE_URL: url,
      EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY: 'sb_secret_fixture',
    }),
  ).toThrow();
});

test('refreshes an expired access token using the secure refresh token', async () => {
  const fetch = jest
    .spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(response(401))
    .mockResolvedValueOnce(
      response(200, { access_token: 'renewed-jwt', refresh_token: 'renewed-refresh', user }),
    );
  const adapter = createSupabaseAuthAdapter(url, key, redirectUrl, 'link');

  await expect(adapter.restoreSession('expired-jwt', 'stored-refresh')).resolves.toEqual({
    accessToken: 'renewed-jwt',
    refreshToken: 'renewed-refresh',
    userId: user.id,
    email: user.email,
  });
  expect(fetch).toHaveBeenNthCalledWith(
    2,
    `${url}/auth/v1/token?grant_type=refresh_token`,
    expect.objectContaining({ body: JSON.stringify({ refresh_token: 'stored-refresh' }) }),
  );
});

test('explains the Supabase default email delivery restrictions', async () => {
  jest
    .spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(response(400, { code: 'email_address_not_authorized' }));
  const adapter = createSupabaseAuthAdapter(url, key, redirectUrl, 'link');

  await expect(adapter.startEmailSignIn(user.email)).rejects.toMatchObject({
    message:
      'This demo can email only project-team addresses. Configure SMTP to invite other residents.',
  });
});

test('sends default magic links to the app callback and validates the returned session', async () => {
  const fetch = jest
    .spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(response(200, {}))
    .mockResolvedValueOnce(response(200, user));
  const adapter = createSupabaseAuthAdapter(url, key, redirectUrl, 'link');

  await expect(adapter.startEmailSignIn(user.email)).resolves.toEqual({
    codeRequired: false,
    linkSent: true,
  });
  await expect(
    adapter.acceptEmailLink?.(
      `${redirectUrl}#access_token=fixture-jwt&refresh_token=ignored&type=magiclink`,
    ),
  ).resolves.toEqual({
    accessToken: 'fixture-jwt',
    refreshToken: 'ignored',
    userId: user.id,
    email: user.email,
  });
  await expect(
    adapter.acceptEmailLink?.('boroughbuddy://untrusted/callback#access_token=attacker'),
  ).resolves.toBeNull();
  expect(fetch).toHaveBeenNthCalledWith(
    1,
    `${url}/auth/v1/otp?redirect_to=${encodeURIComponent(redirectUrl)}`,
    expect.objectContaining({ body: JSON.stringify({ email: user.email, create_user: true }) }),
  );
  expect(fetch).toHaveBeenNthCalledWith(
    2,
    `${url}/auth/v1/user`,
    expect.objectContaining({
      headers: expect.objectContaining({ Authorization: 'Bearer fixture-jwt' }),
    }),
  );
});
