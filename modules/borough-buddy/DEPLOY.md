# Deploying Borough Buddy

Three steps: host the API, point the app at it, then build and submit the iOS app.
Nothing secret goes in git. Keys are entered in the Render and Expo dashboards.

## 1. Host the API on Render (free plan works)

Needs a Render account (render.com) with access to this GitHub repo.

1. In Render, choose **New > Blueprint** and pick this repo and the branch to deploy.
2. Set **Blueprint path** to `modules/borough-buddy/render.yaml` and apply it.
   Render creates two things:
   - `borough-buddy-db`, a Postgres database
   - `borough-buddy-api`, the Express + Prisma server (`server/`)
3. Render asks for the optional model keys (`BOROUGH_BUDDY_BEDROCK_MODEL`,
   `AWS_BEARER_TOKEN_BEDROCK`, `OPENROUTER_API_KEY`). Leave them blank to use the
   rule-based planner, or paste the team's key. They stay in Render, never in git.
4. Wait for the first deploy, then open `https://<your-service>.onrender.com/health`.
   It should show `{"status":"ok"}`.

What happens on each start (`npm run render:start`): Prisma syncs the tables, the demo
residents are seeded only if the database is empty (so real data survives restarts),
and the server listens on Render's `PORT`. Local development still uses SQLite.

Free plan limits: the server sleeps after about 15 minutes idle, so the first request
after that takes up to a minute. Render's free Postgres expires after 30 days. Upgrade
both before a real launch or App Store review.

## 2. Point the app at the hosted API

The app reads `EXPO_PUBLIC_API_URL` (validated in `mobile/src/config/env.ts`).

- `mobile/eas.json` sets it to `https://borough-buddy-api.onrender.com` for the
  `preview` and `production` builds. If Render gave the service a different URL,
  change it there (both profiles) before building.
- For local testing against the hosted API: put
  `EXPO_PUBLIC_API_URL=https://<your-service>.onrender.com` in `mobile/.env.local`.

This value is bundled into the app, so it must never be a secret.

## 3. Build and submit the iOS app (EAS)

Needs an Apple Developer account with App Store Connect access, and a free Expo account.

```bash
cd modules/borough-buddy/mobile
pnpm install
npm install -g eas-cli
eas login
eas init                      # links an Expo project; adds extra.eas.projectId to app.json
```

Before the first build, change `ios.bundleIdentifier` in `mobile/app.json` from the
placeholder `com.boroughbuddy.app` to an ID your Apple team owns (for example
`com.<yourname>.boroughbuddy`). Commit that and the `projectId` change.

```bash
eas build -p ios --profile production    # EAS asks to sign in to Apple and makes the certificates
eas submit -p ios --latest               # uploads that build to App Store Connect / TestFlight
```

- `eas build -p ios --profile preview` makes an internal test build instead.
- Build numbers are counted by EAS (`appVersionSource: remote`, `autoIncrement`).
  Change the store version with `version` in `app.json`.
- `ITSAppUsesNonExemptEncryption: false` is set, so App Store Connect won't ask the
  export-compliance question for each build.

## Before App Store review (still to do)

Apple will reject the app without these:

- **Privacy policy URL.** App Store Connect requires one, plus the App Privacy answers
  (the app collects email, first name, neighbourhood area, interests and availability).
- **Real sign-in, or a reviewer login.** The server's sign-in is still a mock: no email
  is sent and any code works. For review, either add real email codes, or give Apple
  a demo account in App Review notes (for example `maya@demo.boroughbuddy.test`, any
  code) and explain the app is a New Brunswick pilot.
- **Account deletion.** Profile has "Delete account", but it only files a request.
  Apple expects deletion to actually happen (or a clear way it is completed).
- **A server that stays up.** Reviewers may open the app hours later; a sleeping free
  server or expired database looks like a broken app.
