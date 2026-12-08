import { z } from 'zod';

const booleanString = z
  .enum(['true', 'false'])
  .default('false')
  .transform((value) => value === 'true');

const EnvSchema = z.object({
  // The app always talks to the Borough Buddy REST API (../server). Defaults to a local dev
  // server so `pnpm start` in mobile/ works with no extra configuration.
  EXPO_PUBLIC_API_URL: z.preprocess(
    (value) => (value === '' ? undefined : value),
    z.url().default('http://localhost:8000'),
  ),
  // Read only by the in-memory mock used in tests (src/api/mockClient.ts).
  EXPO_PUBLIC_DEMO_EMPTY_NEARBY: booleanString,
});

export type Env = z.infer<typeof EnvSchema>;

export function parseEnv(raw: Record<string, string | undefined>): Env {
  const result = EnvSchema.safeParse(raw);
  if (!result.success) {
    throw new Error(`Invalid app environment: ${z.prettifyError(result.error)}`);
  }
  return result.data;
}

// Expo only inlines EXPO_PUBLIC_* values when they are referenced statically like this.
export const env: Env = parseEnv({
  EXPO_PUBLIC_API_URL: process.env.EXPO_PUBLIC_API_URL,
  EXPO_PUBLIC_DEMO_EMPTY_NEARBY: process.env.EXPO_PUBLIC_DEMO_EMPTY_NEARBY,
});
