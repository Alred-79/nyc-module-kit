import { Platform } from 'react-native';
import { toByteArray } from 'base64-js';
import * as SecureStore from 'expo-secure-store';
import { randomUUID } from 'expo-crypto';
import AsyncStorage from '@react-native-async-storage/async-storage';
import type { Finding, Report, Shift } from './types';

const apiOrigin = process.env.EXPO_PUBLIC_API_URL;
const defaultOrigin =
  Platform.OS === 'android' ? 'http://10.0.2.2:8000' : 'http://127.0.0.1:8000';
export const base = (
  apiOrigin === 'same-origin' || apiOrigin === '/'
    ? (Platform.OS === 'web' && globalThis.location?.origin) || defaultOrigin
    : apiOrigin || defaultOrigin
).replace(/\/$/, '');
export const clientId = process.env.EXPO_PUBLIC_COGNITO_CLIENT_ID || '';
const region = process.env.EXPO_PUBLIC_AWS_REGION || 'us-east-2';
export type Session = {
  token: string;
  refresh?: string;
  owner: string;
  mode: 'fixture' | 'live';
  auth?: 'local' | 'cognito';
};
const tokenKey =
  'curbside.session.' +
  encodeURIComponent(base + clientId).replace(/[^\w.-]/g, '_');
function browserSessionStore() {
  // Demo identities have no sign-in form. Keep that device's fixture library accessible across visits.
  return clientId ? globalThis.sessionStorage : globalThis.localStorage;
}
function sessionKey(mode?: Session['mode']) {
  return !clientId && mode === 'live' ? tokenKey + '.live' : tokenKey;
}
const lastModeKey = tokenKey + '.last-mode';
async function localValue(key: string) {
  return Platform.OS === 'web'
    ? browserSessionStore()?.getItem(key)
    : SecureStore.getItemAsync(key);
}
export async function loadSession(
  mode?: Session['mode']
): Promise<Session | null> {
  const lastMode = !clientId && !mode ? await localValue(lastModeKey) : null;
  const raw = await localValue(
    sessionKey(mode || (lastMode === 'live' ? 'live' : undefined))
  );
  try {
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}
export async function writeSession(
  session: Session | null,
  previousMode?: Session['mode']
) {
  const key = sessionKey(session?.mode || previousMode);
  if (Platform.OS === 'web') {
    if (session) browserSessionStore()?.setItem(key, JSON.stringify(session));
    else browserSessionStore()?.removeItem(key);
  } else if (session)
    await SecureStore.setItemAsync(key, JSON.stringify(session));
  else await SecureStore.deleteItemAsync(key);
  if (!clientId && session) {
    if (Platform.OS === 'web')
      browserSessionStore()?.setItem(lastModeKey, session.mode);
    else await SecureStore.setItemAsync(lastModeKey, session.mode);
  }
}
export class HttpError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message);
  }
}
export async function api<T>(
  path: string,
  session: Session | null,
  method = 'GET',
  body?: unknown,
  extra?: Record<string, string>
): Promise<T> {
  const loopback = ['localhost', '127.0.0.1', '[::1]', '10.0.2.2'].includes(
    new URL(base).hostname
  );
  if (
    session?.mode === 'live' &&
    !base.startsWith('https://') &&
    !(session.auth === 'local' && loopback)
  )
    throw Error('Set an HTTPS API address before signing in.');
  const res = await fetch(base + path, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(session ? { Authorization: 'Bearer ' + session.token } : {}),
      ...extra,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(
      path.endsWith('/ask') ||
        path.endsWith('/extract') ||
        path === '/v1/shift-comparisons'
        ? 125000
        : 18000
    ),
  });
  const json = await res.json().catch(() => ({}));
  if (!res.ok)
    throw new HttpError(
      res.status,
      typeof json.detail === 'string'
        ? json.detail
        : Array.isArray(json.detail)
          ? json.detail
              .map((d: { loc?: string[]; msg: string }) =>
                [d.loc?.slice(1).join('.'), d.msg].filter(Boolean).join(' ')
              )
              .join(' · ')
          : 'Request failed (' + res.status + ').'
    );
  return json as T;
}
export async function demoSession(
  mode: Session['mode'] = 'fixture'
): Promise<Session> {
  const { access_token } = await api<{ access_token: string }>(
    '/v1/demo-session',
    null,
    'POST',
    {}
  );
  return { token: access_token, owner: randomUUID(), mode, auth: 'local' };
}
type AuthReply = {
  AuthenticationResult?: { AccessToken: string; RefreshToken?: string };
  ChallengeName?: string;
  Session?: string;
  ChallengeParameters?: Record<string, string>;
};
async function cognito(action: string, body: unknown): Promise<AuthReply> {
  const res = await fetch('https://cognito-idp.' + region + '.amazonaws.com/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-amz-json-1.1',
      'X-Amz-Target': 'AWSCognitoIdentityProviderService.' + action,
    },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(18000),
  });
  const data = await res.json();
  if (!res.ok) throw Error(data.message || 'Sign-in failed.');
  return data;
}
export async function signIn(
  username: string,
  password: string,
  newSession?: string
): Promise<Session | { challenge: string; username: string }> {
  if (!base.startsWith('https://'))
    throw Error('The live API address must use HTTPS.');
  const result = newSession
    ? await cognito('RespondToAuthChallenge', {
        ClientId: clientId,
        ChallengeName: 'NEW_PASSWORD_REQUIRED',
        Session: newSession,
        ChallengeResponses: { USERNAME: username, NEW_PASSWORD: password },
      })
    : await cognito('InitiateAuth', {
        ClientId: clientId,
        AuthFlow: 'USER_PASSWORD_AUTH',
        AuthParameters: { USERNAME: username, PASSWORD: password },
      });
  if (result.ChallengeName === 'NEW_PASSWORD_REQUIRED' && result.Session)
    return {
      challenge: result.Session,
      username: result.ChallengeParameters?.USER_ID_FOR_SRP || username,
    };
  if (!result.AuthenticationResult)
    throw Error(
      'This sign-in challenge requires help from your workspace administrator.'
    );
  const payload = result.AuthenticationResult.AccessToken.split('.')[1];
  const padded = payload.padEnd(Math.ceil(payload.length / 4) * 4, '=');
  const claims = JSON.parse(String.fromCharCode(...toByteArray(padded)));
  if (typeof claims.sub !== 'string' || !claims.sub)
    throw Error('The sign-in result has no operator identity.');
  return {
    mode: 'live',
    owner: claims.sub,
    token: result.AuthenticationResult.AccessToken,
    refresh: result.AuthenticationResult.RefreshToken,
  };
}
export async function renew(session: Session): Promise<Session> {
  const result = await cognito('InitiateAuth', {
    ClientId: clientId,
    AuthFlow: 'REFRESH_TOKEN_AUTH',
    AuthParameters: { REFRESH_TOKEN: session.refresh },
  });
  if (!result.AuthenticationResult) throw Error('Please sign in again.');
  return { ...session, token: result.AuthenticationResult.AccessToken };
}
export const cacheKey = (session: Session) =>
  'curbside.v1.' + base + '.' + clientId + '.' + session.owner;
export async function savedLocal(session: Session): Promise<Report[]> {
  const value = await AsyncStorage.getItem(cacheKey(session));
  return value ? JSON.parse(value) : [];
}
export async function cacheReport(session: Session, report: Report) {
  const current = await savedLocal(session);
  await AsyncStorage.setItem(
    cacheKey(session),
    JSON.stringify([report, ...current.filter((x) => x.id !== report.id)])
  );
}
export type Request = <T>(
  path: string,
  method?: string,
  body?: unknown,
  extra?: Record<string, string>
) => Promise<T>;
export async function runJob(
  requestApi: Request,
  kind: 'recommendation' | 'compliance',
  request: Shift | Finding,
  stage: (s: string) => void
): Promise<Report> {
  stage(kind === 'compliance' ? 'Checking NYC guidance…' : 'Queueing request…');
  const { id, status } = await requestApi<{ id: string; status: string }>(
    '/v1/' + kind + '-jobs',
    'POST',
    request,
    { 'Idempotency-Key': randomUUID() }
  );
  if (status === 'completed') return requestApi('/v1/reports/' + id);
  for (let i = 0; i < 160; i++) {
    const job = await requestApi<{
      status: string;
      stage: string;
      report_id?: string;
      error?: string;
    }>('/v1/jobs/' + id);
    stage(job.stage || job.status);
    if (
      (job.status === 'completed' || job.status === 'partial') &&
      job.report_id
    )
      return requestApi('/v1/reports/' + job.report_id);
    if (job.status === 'failed')
      throw Error(job.error || 'The report could not be completed.');
    await new Promise((resolve) =>
      setTimeout(resolve, Math.min(350 + i * 65, 2000))
    );
  }
  throw Error(
    'The report is taking longer than expected. Please try again later.'
  );
}
