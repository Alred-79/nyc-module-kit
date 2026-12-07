import { z } from 'zod';

const booleanString = z
  .enum(['true', 'false'])
  .default('false')
  .transform((value) => value === 'true');

const EnvSchema = z
  .object({
    EXPO_PUBLIC_API_MODE: z.enum(['mock', 'remote']).default('mock'),
    EXPO_PUBLIC_API_URL: z
      .union([z.literal(''), z.url()])
      .optional()
      .transform((value) => (value ? value : undefined)),
    EXPO_PUBLIC_SUPABASE_URL: z.url().optional(),
    EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY: z.string().startsWith('sb_publishable_').optional(),
    EXPO_PUBLIC_DEMO_EMPTY_NEARBY: booleanString,
  })
  .refine((env) => env.EXPO_PUBLIC_API_MODE !== 'remote' || env.EXPO_PUBLIC_API_URL, {
    message: 'EXPO_PUBLIC_API_URL is required when EXPO_PUBLIC_API_MODE=remote',
    path: ['EXPO_PUBLIC_API_URL'],
  })
  .refine(
    (env) =>
      Boolean(env.EXPO_PUBLIC_SUPABASE_URL) === Boolean(env.EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY),
    {
      message: 'Set both Supabase public settings to use Supabase sign-in',
      path: ['EXPO_PUBLIC_SUPABASE_URL'],
    },
  )
  .refine(
    (env) => !env.EXPO_PUBLIC_SUPABASE_URL || env.EXPO_PUBLIC_SUPABASE_URL.startsWith('https://'),
    {
      message: 'Supabase sign-in requires an HTTPS project URL',
      path: ['EXPO_PUBLIC_SUPABASE_URL'],
    },
  );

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
  EXPO_PUBLIC_API_MODE: process.env.EXPO_PUBLIC_API_MODE,
  EXPO_PUBLIC_API_URL: process.env.EXPO_PUBLIC_API_URL,
  EXPO_PUBLIC_SUPABASE_URL: process.env.EXPO_PUBLIC_SUPABASE_URL,
  EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY: process.env.EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
  EXPO_PUBLIC_DEMO_EMPTY_NEARBY: process.env.EXPO_PUBLIC_DEMO_EMPTY_NEARBY,
});
