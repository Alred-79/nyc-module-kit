import type {
  AuthSession,
  GroupSummary,
  HomeFeedResponse,
  MeetupProposal,
  PublicVenueSummary,
  RsvpDecision,
  SafetyActionRequest,
  SafetyActionResponse,
  UpdateProfileInput,
  UserProfile,
} from '@/api/contracts';
import type { MockDevSettings } from '@/api/mockData';
import * as Linking from 'expo-linking';
import { createMockApi, mockAuthAdapter, mockDevTools } from '@/api/mockClient';
import { createRemoteApi, createRemoteAuthAdapter } from '@/api/remoteClient';
import { createSupabaseAuthAdapter } from '@/api/supabaseAuth';
import { env } from '@/config/env';

/** The only data surface screens may use. Bound to the signed-in user's session. */
export interface BoroughBuddyApi {
  getMe(): Promise<UserProfile>;
  updateProfile(input: UpdateProfileInput): Promise<UserProfile>;
  getHomeFeed(): Promise<HomeFeedResponse>;
  /** Only ever called from an explicit user tap. Idempotent. */
  respondToMeetup(meetupId: string, decision: RsvpDecision): Promise<MeetupProposal>;
  getGroups(): Promise<GroupSummary[]>;
  /** Member 4 (event details & RSVP). */
  getMeetupById(id: string): Promise<MeetupProposal>;
  /** Member 5 (venue details). */
  getVenueById(id: string): Promise<PublicVenueSummary>;
  /** Member 2 (account safety). */
  submitSafetyAction(payload: SafetyActionRequest): Promise<SafetyActionResponse>;
}

export interface DemoAccount {
  userId: string;
  firstName: string;
  tagline: string;
}

export interface AuthAdapter {
  readonly mode: 'mock' | 'remote';
  /** Starts email sign-in or sign-up. It may send a code or a magic link. */
  startEmailSignIn(email: string): Promise<{ codeRequired: boolean; linkSent?: boolean }>;
  verifyEmailCode(email: string, code?: string): Promise<AuthSession>;
  /** Validates a provider callback URL and restores its session, when supported. */
  acceptEmailLink?(url: string): Promise<AuthSession | null>;
  /** Exchanges a stored access token for a session, or null if it is no longer valid. */
  restoreSession(accessToken: string, refreshToken?: string): Promise<AuthSession | null>;
  signOut(session: AuthSession): Promise<void>;
  /** Mock mode only: made-up demo residents. */
  listDemoAccounts?(): Promise<DemoAccount[]>;
  signInAsDemo?(userId: string): Promise<AuthSession>;
}

/** Mock mode only: QA switches for demo rehearsal. */
export interface MockDevTools {
  getSettings(): Promise<MockDevSettings>;
  setForceEmptyNearby(value: boolean): Promise<void>;
  setSimulateError(value: boolean): Promise<void>;
  resetDemoData(): Promise<void>;
}

const isMock = env.EXPO_PUBLIC_API_MODE === 'mock';

function selectAuthAdapter(): AuthAdapter {
  if (isMock) return mockAuthAdapter;
  if (env.EXPO_PUBLIC_SUPABASE_URL && env.EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY) {
    return createSupabaseAuthAdapter(
      env.EXPO_PUBLIC_SUPABASE_URL,
      env.EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
      Linking.createURL('auth/callback'),
      'link',
    );
  }
  return createRemoteAuthAdapter(env.EXPO_PUBLIC_API_URL ?? '');
}

export const authAdapter = selectAuthAdapter();

export const devTools: MockDevTools | null = isMock ? mockDevTools : null;

export function createApi(session: AuthSession): BoroughBuddyApi {
  return isMock ? createMockApi(session) : createRemoteApi(session, env.EXPO_PUBLIC_API_URL ?? '');
}
