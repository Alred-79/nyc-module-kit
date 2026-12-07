import { drizzleAdapter } from "better-auth/adapters/drizzle";
import { betterAuth } from "better-auth";
import { emailOTP } from "better-auth/plugins";
import { expo } from "@better-auth/expo";
import { authDb, schema } from "@boroughbuddy/db";
import { v7 } from "uuid";
import { sendSignInCode } from "./mailer.js";

const secret = process.env.AUTH_SECRET;
if (!secret || secret.length < 32) {
  throw new Error("AUTH_SECRET must contain at least 32 characters");
}

export const authBaseURL =
  process.env.AUTH_BASE_URL ??
  process.env.RENDER_EXTERNAL_URL ??
  "http://localhost:4000";
const passwordMode = process.env.BOROUGH_BUDDY_AUTH_MODE === "password";
export const clientOrigin =
  process.env.CLIENT_ORIGIN ??
  process.env.RENDER_EXTERNAL_URL ??
  "http://localhost:8081";
const trustedOrigins = [clientOrigin, "boroughbuddy://"];
if (process.env.NODE_ENV !== "production") trustedOrigins.push("exp://");

export const auth = betterAuth({
  appName: "Borough Buddy",
  baseURL: authBaseURL,
  secret,
  trustedOrigins,
  logger: { disabled: true },
  database: drizzleAdapter(authDb, {
    provider: "pg",
    schema: {
      user: schema.users,
      session: schema.sessions,
      account: schema.accounts,
      verification: schema.verifications,
    },
  }),
  emailAndPassword: {
    enabled: passwordMode,
    minPasswordLength: 12,
    maxPasswordLength: 128,
    requireEmailVerification: false,
  },
  account: { accountLinking: { enabled: false } },
  advanced: {
    database: {
      generateId: () => v7(),
    },
  },
  plugins: [
    ...(!passwordMode
      ? [
          emailOTP({
            otpLength: 6,
            expiresIn: 300,
            allowedAttempts: 3,
            async sendVerificationOTP({ email, otp, type }) {
              if (type === "sign-in") {
                await sendSignInCode(email, otp);
              }
            },
          }),
        ]
      : []),
    expo(),
  ],
});
