import { z } from 'zod';

import type { AuthAdapter } from '@/api/client';
import { AuthSessionSchema } from '@/api/contracts';
import { ApiError } from '@/api/errors';

const userSchema = z.object({ id: z.uuid(), email: z.email() });
const authErrorSchema = z.object({
  code: z.string().optional(),
  error_code: z.string().optional(),
});
const verificationSchema = z.object({
  access_token: z.string().min(1),
  refresh_token: z.string().min(1).optional(),
  user: userSchema,
});

function sessionFromTokenResponse(
  response: z.infer<typeof verificationSchema>,
  refreshToken?: string,
) {
  return AuthSessionSchema.parse({
    accessToken: response.access_token,
    refreshToken: response.refresh_token ?? refreshToken,
    userId: response.user.id,
    email: response.user.email,
  });
}

export function createSupabaseAuthAdapter(
  url: string,
  publishableKey: string,
  redirectUrl: string,
  emailMode: 'code' | 'link' = 'code',
): AuthAdapter {
  const origin = new URL(url).origin;
  const callback = new URL(redirectUrl);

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
      const body = await response.json().catch(() => null);
      const providerError = authErrorSchema.safeParse(body);
      const code = providerError.success
        ? (providerError.data.code ?? providerError.data.error_code)
        : undefined;
      if (code === 'email_address_not_authorized') {
        throw new ApiError(
          'validation',
          'This demo can email only project-team addresses. Configure SMTP to invite other residents.',
          response.status,
        );
      }
      if (code === 'over_email_send_rate_limit') {
        throw new ApiError(
          'server',
          'The demo email limit was reached. Wait before requesting another sign-in link.',
          response.status,
        );
      }
      if (response.status === 401 || response.status === 403) throw new ApiError('unauthorized');
      if (response.status === 400 || response.status === 422) throw new ApiError('validation');
      if (response.status === 429) throw new ApiError('server', undefined, response.status);
      throw new ApiError('server');
    }
    return response.status === 204 ? null : response.json().catch(() => null);
  }

  return {
    mode: 'remote',
    async startEmailSignIn(email) {
      const path =
        emailMode === 'link'
          ? `otp?${new URLSearchParams({ redirect_to: callback.toString() })}`
          : 'otp';
      await auth(path, { body: { email: email.trim().toLowerCase(), create_user: true } });
      return emailMode === 'link'
        ? { codeRequired: false, linkSent: true }
        : { codeRequired: true };
    },
    async verifyEmailCode(email, code) {
      if (!code) throw new ApiError('validation', 'Enter the code we emailed you.');
      const result = verificationSchema.safeParse(
        await auth('verify', {
          body: { email: email.trim().toLowerCase(), token: code, type: 'email' },
        }),
      );
      if (!result.success) throw new ApiError('invalid_response');
      return sessionFromTokenResponse(result.data);
    },
    async restoreSession(accessToken, refreshToken) {
      try {
        const user = userSchema.safeParse(await auth('user', { token: accessToken }));
        if (!user.success) throw new ApiError('invalid_response');
        return AuthSessionSchema.parse({
          accessToken,
          refreshToken,
          userId: user.data.id,
          email: user.data.email,
        });
      } catch (error) {
        if (error instanceof ApiError && error.code === 'unauthorized') {
          if (!refreshToken) return null;
          try {
            const refreshed = verificationSchema.safeParse(
              await auth('token?grant_type=refresh_token', {
                body: { refresh_token: refreshToken },
              }),
            );
            return refreshed.success
              ? sessionFromTokenResponse(refreshed.data, refreshToken)
              : null;
          } catch (refreshError) {
            if (
              refreshError instanceof ApiError &&
              (refreshError.code === 'unauthorized' || refreshError.code === 'validation')
            ) {
              return null;
            }
            throw refreshError;
          }
        }
        throw error;
      }
    },
    async acceptEmailLink(url) {
      let incoming: URL;
      try {
        incoming = new URL(url);
      } catch {
        return null;
      }
      if (
        incoming.protocol !== callback.protocol ||
        incoming.host !== callback.host ||
        incoming.pathname !== callback.pathname
      ) {
        return null;
      }
      const params = new URLSearchParams(incoming.hash.slice(1));
      const accessToken = params.get('access_token');
      const refreshToken = params.get('refresh_token') ?? undefined;
      const type = params.get('type');
      if (!accessToken || (type && type !== 'magiclink' && type !== 'signup')) return null;
      return this.restoreSession(accessToken, refreshToken);
    },
    async signOut(session) {
      await auth('logout', { token: session.accessToken });
    },
  };
}
