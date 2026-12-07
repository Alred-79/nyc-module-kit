import { z } from 'zod';

import type { AuthAdapter } from '@/api/client';
import { AuthSessionSchema } from '@/api/contracts';
import { ApiError } from '@/api/errors';

const userSchema = z.object({ id: z.uuid(), email: z.email() });
const verificationSchema = z.object({ access_token: z.string().min(1), user: userSchema });

export function createSupabaseAuthAdapter(url: string, publishableKey: string): AuthAdapter {
  const origin = new URL(url).origin;

  async function auth(path: string, options: { token?: string; body?: object } = {}) {
    const headers: Record<string, string> = { apikey: publishableKey, Accept: 'application/json' };
    if (options.token) headers.Authorization = `Bearer ${options.token}`;
    if (options.body) headers['Content-Type'] = 'application/json';
    let response: Response;
    try {
      response = await fetch(`${origin}/auth/v1/${path}`, {
        method: options.body || path === 'logout' ? 'POST' : 'GET',
        headers,
        redirect: 'error',
        body: options.body ? JSON.stringify(options.body) : undefined,
      });
    } catch {
      throw new ApiError('network');
    }
    if (!response.ok) {
      if (response.status === 401 || response.status === 403) throw new ApiError('unauthorized');
      if (response.status === 400 || response.status === 422) throw new ApiError('validation');
      throw new ApiError('server');
    }
    return response.status === 204 ? null : response.json().catch(() => null);
  }

  return {
    mode: 'remote',
    async startEmailSignIn(email) {
      await auth('otp', { body: { email: email.trim().toLowerCase(), create_user: true } });
      return { codeRequired: true };
    },
    async verifyEmailCode(email, code) {
      if (!code) throw new ApiError('validation', 'Enter the code we emailed you.');
      const result = verificationSchema.safeParse(
        await auth('verify', {
          body: { email: email.trim().toLowerCase(), token: code, type: 'email' },
        }),
      );
      if (!result.success) throw new ApiError('invalid_response');
      return AuthSessionSchema.parse({
        accessToken: result.data.access_token,
        userId: result.data.user.id,
        email: result.data.user.email,
      });
    },
    async restoreSession(accessToken) {
      try {
        const user = userSchema.safeParse(await auth('user', { token: accessToken }));
        if (!user.success) throw new ApiError('invalid_response');
        return AuthSessionSchema.parse({
          accessToken,
          userId: user.data.id,
          email: user.data.email,
        });
      } catch (error) {
        if (error instanceof ApiError && error.code === 'unauthorized') return null;
        throw error;
      }
    },
    async signOut(session) {
      await auth('logout', { token: session.accessToken });
    },
  };
}
