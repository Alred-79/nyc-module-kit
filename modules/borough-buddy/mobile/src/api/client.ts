import type {
  AuthSession,
  GroupSummary,
  HomeFeedResponse,
  MeetupProposal,
  PublicVenueSummary,
  RsvpDecision,
  SafetyActionRequest,
  SafetyActionResponse,
  UpdatePersonalizationInput,
  UpdateProfileInput,
  UserProfile,
} from '@/api/contracts';
import type { MockDevSettings } from '@/api/mockData';
import { createRemoteApi, createRemoteAuthAdapter } from '@/api/remoteClient';
import { env } from '@/config/env';

/** The only data surface screens may use. Bound to the signed-in user's session. */
export interface BoroughBuddyApi {
  getMe(): Promise<UserProfile>;
  updateProfile(input: UpdateProfileInput): Promise<UserProfile>;
  updatePersonalization(input: UpdatePersonalizationInput): Promise<UserProfile>;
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

/** The removed on-device mock backend exposed QA switches; the REST API has no equivalent. */
export interface MockDevTools {
  getSettings(): Promise<MockDevSettings>;
  setForceEmptyNearby(value: boolean): Promise<void>;
  setSimulateError(value: boolean): Promise<void>;
  resetDemoData(): Promise<void>;
}

// The app is integrated against the Borough Buddy REST API (see ../server). All profile,
// feed, group, meetup, venue, safety, and session data comes from it — nothing is persisted
// to the device except the auth token itself (see auth/tokenStorage.ts).
export const authAdapter = createRemoteAuthAdapter(env.EXPO_PUBLIC_API_URL);

/** Mock-only QA switches are gone from the runtime; keep the slot for the test harness. */
export const devTools: MockDevTools | null = null;

export function createApi(session: AuthSession): BoroughBuddyApi {
  return createRemoteApi(session, env.EXPO_PUBLIC_API_URL);
}
