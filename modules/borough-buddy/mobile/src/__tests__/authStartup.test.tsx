import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import * as Linking from 'expo-linking';
import type { ReactNode } from 'react';

import { authAdapter } from '@/api/client';
import type { AuthSession } from '@/api/contracts';
import { AuthProvider, useAuth } from '@/auth/AuthContext';
import { clearAccessToken, readAccessToken, saveSessionTokens } from '@/auth/tokenStorage';

jest.mock('expo-linking', () => ({
  addEventListener: jest.fn(() => ({ remove: jest.fn() })),
  getInitialURL: jest.fn(),
}));

jest.mock('@/api/client', () => ({
  authAdapter: { mode: 'remote', restoreSession: jest.fn(), acceptEmailLink: jest.fn() },
  createApi: jest.fn(),
}));

afterEach(async () => {
  await clearAccessToken();
  jest.clearAllMocks();
});

test('a cold-start email link replaces the stored session after restoration finishes', async () => {
  const previous = { accessToken: 'old', userId: 'old', email: 'old@example.test' };
  const linked = { accessToken: 'new', userId: 'new', email: 'new@example.test' };
  let resolveRestore!: (session: AuthSession) => void;
  jest.mocked(authAdapter.restoreSession).mockReturnValue(
    new Promise((resolve) => {
      resolveRestore = resolve;
    }),
  );
  jest.mocked(authAdapter.acceptEmailLink!).mockResolvedValue(linked);
  const callback = 'boroughbuddy://auth/callback';
  jest.mocked(Linking.getInitialURL).mockResolvedValue(callback);
  await saveSessionTokens(previous.accessToken);

  const queryClient = new QueryClient();
  const { result } = await renderHook(useAuth, {
    wrapper: ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={queryClient}>
        <AuthProvider>{children}</AuthProvider>
      </QueryClientProvider>
    ),
  });
  await waitFor(() => expect(authAdapter.restoreSession).toHaveBeenCalledWith('old', undefined));
  expect(authAdapter.acceptEmailLink).not.toHaveBeenCalled();

  await act(async () => resolveRestore(previous));
  await waitFor(() => expect(result.current.session).toEqual(linked));
  expect(authAdapter.acceptEmailLink).toHaveBeenCalledWith(callback);
  await expect(readAccessToken()).resolves.toBe('new');
});
