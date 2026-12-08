import {
  clearAccessToken,
  readAccessToken,
  readRefreshToken,
  saveSessionTokens,
} from '@/auth/tokenStorage';

afterEach(async () => {
  await clearAccessToken();
});

test('stores access and refresh tokens and clears both together', async () => {
  await saveSessionTokens('access-fixture', 'refresh-fixture');
  await expect(readAccessToken()).resolves.toBe('access-fixture');
  await expect(readRefreshToken()).resolves.toBe('refresh-fixture');

  await clearAccessToken();
  await expect(readAccessToken()).resolves.toBeNull();
  await expect(readRefreshToken()).resolves.toBeNull();
});

test('removes an older refresh token when saving an access-only session', async () => {
  await saveSessionTokens('access-fixture', 'refresh-fixture');
  await saveSessionTokens('next-access-fixture');

  await expect(readAccessToken()).resolves.toBe('next-access-fixture');
  await expect(readRefreshToken()).resolves.toBeNull();
});
