# NYC Agent: Shared Plan

Every team plan builds on this file. It defines the product, how the four modules fit together, the shared shapes, events, tools and rules, and the one AWS setup everyone deploys to.

**How to read it.** Sections and rows marked **FIXED** are the seams between teams: shapes, event names and payloads, cross-module tool names and their reply shape, rules, consent, approval and safety. Change them only through the owner (rule 10). Everything marked **Suggested** is a starting point: your team decides, and your spec PR says what you chose.

Data facts carry the date they were checked. AWS prices were read on official AWS pages on 2026-12-04; check again before you rely on one.

---

## 1. The product

**One proactive NYC agent.** It works on standing goals for each person, notices city changes before they do, coordinates people with each other, and **acts on its own within standing permissions the person grants; anything outside them, it asks first** (bounded autonomy, §5.3).

- **City layer:** records what changes in NYC data, maps addresses to city records, routes each change to the people who care, and runs tested NYC procedures (playbooks).
- **People layer:** people, or their own AI through our MCP App, post what they want to do. A coordination service matches them, checks the plan against the city layer, gets approvals or uses standing permissions, and re-plans when the city changes.
- **One action ledger** for every action: draft → preview → (standing permission covers it, or the person approves) → execute → receipt → undo. Everything the agent did on its own appears in the daily brief under "What I did for you".
- **One front door for outside AIs:** an **MCP App** run by the owner: an MCP server whose tools also return small interactive cards that render inside the person's own Claude or ChatGPT (§5.5), with plain text and a link to our web app for clients that cannot show cards.

We copy what existing apps do well and add the shared layers on top. Novelty is not a goal; usefulness and honesty are.

**The platform (fixed 2026-12-05).** The product is an open NYC **"check a claim" layer**: any person or agent submits a report by photo, voice or text about a building, station or street; a sandbox checks it against official city data and its history; and the result is shared with its sources, a state and a published replay score, on a 3D or map card that others can confirm or contradict. The owner runs the reports database, the verification harness and the 3D card shell; each team owns its report types, its checks and its card layers. The four modules are the first tenants; anyone can add a module that declares report types, a verify handler and a card layer in its manifest. The thesis, the honest moat and the headlines are in [THESIS.md](THESIS.md); hosts, the standard and how to contribute are in [PLATFORM.md](PLATFORM.md).

---

## 2. Modules and owners (FIXED)

The repo bot only lets a team change `modules/<their-module>/`, so each team's shared piece lives in its own module and is called through §7.

| Team (branch) | Module | Users see | Shared piece others call |
|---|---|---|---|
| enRoute (`enroute`) | `enroute-waypoint` | Ask, See and Discover along a route, Trip Watch, step-free routes, elevator reports and re-plans on a verified report; later ideas: Trip Watch extras (slip ledger, overnight checks), e-bike routes, AR-lite, shade walks, Building and Station X-ray as layers on the owner's card shell | **Routes** (`plan_route`, `route_affected`, `latest_departure`, on open data); **shared photo, voice and text `intake`** (every team calls it); the `elevator_out` check and station layer |
| Borough Buddy (`borough-buddy`) | `borough-buddy` | Neighbour groups and meetups (New Brunswick test region), city checks and re-plans, live negotiation, **building groups** (the consent channel for pooled heat logs); later ideas: open-spot fill, Protect My Block, the new-arrival buddy, rain plan, cross-building owner groups | **Coordination service** (intents, matching, plans, `solve_group`); **building-group consent** (`building_group_consents`, `building_group.consent_changed`); the group re-plan layer; no report type of its own |
| Deadlines & Licences (`food-carts`) | `deadlines` | Never Default (hearings), summons reports, the approval ledger, playbooks and PDF packets; later ideas: vendor spot table and vendor day plans (then the vendor fleet), parking tickets, delivery pay check and `earnings_intake`, licence renewals and TLC lists | **Playbooks and evals**, **approval ledger**, **PDF evidence packets** (`render_packet`, E2B); the `summons` check (OATH) and the hearing layer |
| Home & Housing (`first-arrival`) | `home-housing` | Heat Season Case File (pooled heat case), building watch, daily brief, the lease record; later ideas: apartment video case file (`video_intake`), housing lottery alerts, first-month checklist, owner portfolio, 3D lease card extras | **Recorder** (city memory), **matcher**, **daily brief**, **lease record** (`building_record`); the `no_heat` check (HPD) and the heat-by-floor layer |

The owner keeps `foundation/` (shapes, bus, replay, consent helpers, and the **place graph** `place_lookup` in `foundation/places.py`) and `infra/` (the service host, container and deploy workflow, the **web app shell** every module's screens plug into, and the **MCP server** that lists every module's marked tools). Since 2026-12-05 the owner also keeps the **reports database** (`foundation/reports.py`), the **verification harness** (`foundation/verify.py`, runs team checks in E2B), moderation, replay seeds and published scores, and the **3D card shell** (`infra/cards/shell/`, next to the web app and the MCP App) that team layers plug into.

---

## 3. How it fits together

```
 NYC data feeds ──► RECORDER (home-housing) ── city.change ──► MATCHER (home-housing)
 (Socrata, MTA,      diff by row hash          │                key lookup: bbl, bin,
  NWS, Notify NYC)                             │                station, segment, cb …
                                               └─► enRoute Trip Watch     │ goal.match
          ┌──────────────────────────┬──────────────────────────┬──────┴───────────────┐
          ▼                          ▼                          ▼                      ▼
   enRoute                     Borough Buddy                Deadlines             Home & Housing
   routes, Trip Watch,         meetups, block groups,       hearings, licences,   heat case, building
   elevator check              live negotiation             playbooks + evals     watch, lotteries
          │                          │                          │                      │
          └──────────────┬───────────┴──────────────┬───────────┴──────────────────────┘
                         ▼ propose_action()         ▼ card.ready (every team)
               ACTION LEDGER (deadlines)       DAILY BRIEF + fact checker (home-housing)
               grant covers it? run + receipt  ──► email / web app (owner)
               + undo : ask the person         "What I did for you" section
               action.<status> back to the
               team that proposed

 Outside AIs ── MCP ──► MCP App (owner, infra/): tools from all four modules + ui:// cards
                         rendered inside the person's Claude / ChatGPT (text + link fallback)

 CHECK A CLAIM (owner: foundation/ reports + verify harness, infra/ card shell)
 person or agent ─ intake (enRoute, shared) ─► report_submit ─► REPORTS DB ─ report.created
   ─► verify_report (owner harness, E2B) ─► team handler for the kind:
        elevator_out (enRoute) | no_heat (home-housing) | summons (deadlines) | flood (owner, optional)
   ─► Verification (sources + as-of, result, replay score) ─► report.verified / report.contradicted
   ─► 3D card shell + team layers (others confirm or contradict via app-only report_confirm)
   ─► enRoute route_affected / latest_departure ─► Borough Buddy re-plan ─► each person approves
```

All four modules run **in one Python service** (§5). The arrows are in-process function calls and events, not network hops.

---

## 4. What is fixed and what is yours

| FIXED (change only through the owner) | Yours (say what you chose in your spec PR) |
|---|---|
| Shapes in §6 and the key types | Internal tables, files, caches and indexes |
| Event names and payloads in §8 | How you derive your events, private topics |
| Cross-module tool names, signatures and reply shape in §7 | Internal function names, module layout, helpers |
| The module entry contract in §5.2 | What your agents look like: one agent, sub-agents, or no agent |
| Rules in §11 (evidence, freshness, consent, approval, safety, wording, data) | Prompts, models per step (within the cost rules), UI layout |
| Approval and autonomy semantics in §5.3 (levels, `Grant`, hash, TTL, undo, kill switch, ledger-only executors) | Scoring, ranking, matching heuristics, solver choice; which of your actions you propose as grant-able |
| MCP App rules in §5.5 and E2B rules in §5.6 | Your cards' layout and wording |
| One AWS account, budget caps, no secrets in git (§9, §10) | Which optional AWS service you add, if the owner agrees it is worth its cost |

When a team plan describes internals (function names, sub-agents, screens), read it as a suggested approach.

---

## 5. Architecture: one service (FIXED shape, Suggested internals)

### 5.1 The decision

Four teams, a ~$100 total AWS budget, builders as the only users and one live day do not need a distributed system. We run **one container on one small EC2 instance** with Docker Compose:

```
             phones and laptops (HTTPS)            outside AIs (MCP over HTTPS)
                        │                                     │
                        ▼                                     ▼
 ┌──────────────── EC2 t4g.small, Docker Compose ─────────────────────────────┐
 │  reverse proxy (HTTPS)                                                      │
 │  nyc-agent (Python 3.12): FastAPI + MCP server + scheduler + in-process bus │
 │     ├── modules/enroute-waypoint   (router, jobs, handlers, tools)          │
 │     ├── modules/borough-buddy      (router, jobs, handlers, tools)          │
 │     ├── modules/deadlines          (router, jobs, handlers, tools, ledger)  │
 │     └── modules/home-housing       (router, jobs, handlers, tools, brief)   │
 └──────┬───────────────┬──────────────┬───────────────┬─────────────────────┬┘
        ▼               ▼              ▼               ▼                     ▼
   DynamoDB          S3 bucket     Bedrock          SES email         E2B cloud sandboxes
   (state, outbox,   (snapshots,   (models,         (brief, alerts;   (PDFs, video frames,
    checkpoints)      packets)      text+vision)     sandbox mode)     evals, model-written code)
```

**Hosting options we compared** (official AWS pages, read 2026-12-04):

| Option | Monthly cost if on 24/7 | Verdict |
|---|---|---|
| **EC2 t4g.small (2 GB) + Docker Compose** | Instance about $12 (check the EC2 on-demand page for the current t4g rate) + public IPv4 $0.005/h ≈ $3.65 + small gp3 disk at $0.08/GB-month | **Chosen.** One box, easy to reason about, stop it when idle, logs over SSH or Session Manager |
| ECS Express Mode (Fargate + load balancer) | Fargate ARM about $0.032/vCPU-h and $0.0036/GB-h, plus an Application Load Balancer from $0.0225/h (≈ $16) | Good managed path, but the load balancer alone eats a sixth of the budget. Use it only if the owner wants zero server care |
| Fargate without a load balancer | Same Fargate rates, no ALB | The public IP changes on every deploy, which breaks HTTPS and phone bookmarks |
| App Runner | n/a | **Closed to new customers**; AWS points new users to ECS Express Mode |
| Lightsail | $5 instance (0.5 GB) or $7 nano container (0.25 vCPU, 512 MB) | Too little memory for four modules plus agents |

The shared box only needs to run from the integration phase on. Before that, every team works locally with no AWS at all (§9.5).

**HTTPS is required**, not optional: phone camera and microphone (`intake` photos and voice) and, for later ideas, GPS and compass (Building X-ray) only work on a secure page. The owner puts a reverse proxy with automatic certificates (for example Caddy) in front, on a hostname the owner controls.

### 5.2 Module entry contract (FIXED)

The owner's host (`infra/serve.py`) discovers modules by their `manifest.json` and loads an optional `modules/<module>/service.py`. It may define:

| Name | Type | Host does |
|---|---|---|
| `router` | FastAPI `APIRouter` | Mounts it at `/api/<module>/` |
| `handlers` | `{topic: function(payload)}` | Subscribes each function to that bus topic (§8) |
| `jobs` | `[{"name", "every": "5m" \| "cron": "0 7 * * *", "run": function}]` | Runs it on the shared scheduler, one at a time per job, with a timeout and a log line |
| tool functions | plain functions named in `manifest.json` → `exposes` | Registers them for other modules and, if marked, on the owner's MCP server |
| `screens` (proposed 2026-12-04) | the module's pages and cards | Mounts them in the owner's web app shell |
| `cards` (proposed 2026-12-04) | `{card_name: {"html": "cards/<name>.html", "tool": "<tool>", "fallback": function}}` | Registers each card as a `ui://<module>/<name>` MCP App resource bound to that tool, and uses the same HTML in the web shell (§5.5) |

Keep top-level imports in `service.py` to the standard library and `foundation/`, and import packages inside functions, so CI (no packages, no keys) can still load and test it. A module with no `service.py` still works as a library.

### 5.3 Bounded autonomy: standing permissions, the ledger and Deep Agents interrupts (FIXED semantics)

The agent is meant to be genuinely proactive. It acts on its own **within standing permissions** (`Grant`, §6) that the person grants; anything outside them, it asks. One mechanism, not three. No Lambda, no Step Functions.

**Four levels.** Every action type in a team's manifest declares one level; the ledger enforces it.

| Level | What the agent does | Examples |
|---|---|---|
| **0. Always automatic** (no ledger entry needed; tiers R and L) | Just does it and shows the result | Watch, match, plan, negotiate between members' agents, draft text, build PDF packets, re-check saved trips |
| **1. Automatic under a standing permission** (tier A, and tier S inside an existing group) | Does it if a live `Grant` covers it, then tells the person with an **Undo** button; with no grant it asks | Add a hearing reminder to the app's own calendar; switch a saved trip to a no-stairs route when an elevator goes out; accept a meetup re-plan within the person's distance and time limits; log a heat reading to the heat case; send an in-app match card to members of a group the person already joined |
| **2. Always asks** (tiers D, H, S to new people, anything with personal data leaving the app) | Proposes and waits for the person's own approval, every time | An email or Gmail draft to a landlord; an invite to strangers; sharing any personal key or home address with another person; opening a government form; anything involving money |
| **3. Never** | Refuses and says why | Submitting a city form; paying anything |

**How the ledger decides** (`propose_action`):

1. Store the `Action` (`proposed`, `plan_hash`, `ttl`) as before.
2. If the type is level 1, the proposer is not an outside AI, the person's autonomy is not paused, and the global kill switch is off, look for a live `Grant` with the same `user_id` and `action_type` whose `scope` covers this action (same trip, building, group or goal) and whose `limits` it fits (for example a meetup moved at most 30 minutes and less than 1 km, at most 3 uses a day).
3. **Covered:** the ledger marks the Action `approved` with `decided_by: "grant:<grant_id>"`, calls the executor, stores the receipt, sets `undo_until`, publishes `action.executed`, and posts a "Done for you" card with **Undo** and **Pause these**. The daily brief lists it under "What I did for you".
4. **Not covered:** the old path. Publish `action.proposed` and an approval card. If the agent must wait, its run pauses with Deep Agents' `interrupt_on` on that tool call; state is saved by a LangGraph checkpointer (`DynamoDBSaver` from `langgraph-checkpoint-aws` in the cloud, version 1.3.0 on PyPI, 2026-11-19; SQLite or in-memory locally); the `Action` keeps the run's `thread_id`. The person approves, edits or rejects in the web shell or on the MCP App card (§5.5). `decide()` checks the user, the preview hash and the 15-minute TTL, then the ledger alone calls the executor, stores the receipt, publishes `action.executed` (or `rejected`/`failed`) and resumes the run.
5. A scheduler job marks unanswered actions `expired` and grants past `expires_at` as expired (`grant.changed`).

**"Allow this kind from now on."** Every approval card for a level 1 action has this second button. It opens a grant form in the owner's web app, prefilled with the narrowest scope (this trip, this building, this group), default limits from the team's manifest and a 30-day expiry. The person can narrow or widen it there. Level 2 and 3 actions never offer it.

**Guards.**

- **Undo:** every level 1 executor has an undo function. Undo works until `undo_until` (default 24 hours, or until the event starts). Two undos of the same grant within 7 days pause that grant and ask the person whether to keep it.
- **Rate limits:** per grant (`limits.max_per_day`, default 3) and per person (at most 10 automatic actions a day across all modules). Past the limit, the action falls back to asking.
- **Kill switch:** each person has "Pause all automatic actions" in the web app and on every Done-for-you card. The owner has a global switch (`/nyc/shared/autonomy_enabled` in Parameter Store) that turns every level 1 action back into an ask.
- **Who can grant:** only the person, signed in to the owner's web app. **Agents and outside AIs can propose but never approve, and can never create or widen a grant.** Over MCP they may list a person's grants and revoke or pause one (that only removes power). Actions proposed by an outside AI always ask, even if a grant would cover them.

`decide` and `create_grant` are never exposed to a model, over MCP or anywhere else.

### 5.4 Sponsor tools: where each one earns its place

| Sponsor | Used for | Why it is genuine, not decoration |
|---|---|---|
| **LangChain Deep Agents** | Open-ended steps: the brief writer, intake extraction, case building, member agents in negotiation, playbook steps of kind `llm`; `interrupt_on` + checkpointer for approvals | Planning, sub-agents and human-in-the-loop pauses are what it is for. **Do not** wrap deterministic logic (matching, date math, step-free rules) in an agent; that is code with tests |
| **E2B** | PDF packets (deadlines); photo parsing for shared `intake`; report checks (`verify_<kind>`); later: apartment video frame picking, dedupe and a second face check on frames the phone already blurred (home-housing); backfills of large datasets; agent-written analysis code; eval runs | Runs in **E2B's cloud, called by API** (`e2b-code-interpreter`), not on our box. Untrusted work (model-written code, untrusted files through native tools like ffmpeg, OpenCV and PDF renderers) runs in a fresh sandbox per job with the internet off, no keys inside, a hard timeout, destroyed after, with a logged lifecycle (§5.6) |
| **MCP Apps** (open MCP extension, not a sponsor) | The owner's MCP App: cards inside the person's own Claude or ChatGPT (§5.5) | People use the agent where they already chat; approvals stay the person's own click |
| **AWS Bedrock** | Every model call (text and vision) | One bill under the budget, IAM instead of API keys, per-module tags for cost |
| **AWS DynamoDB, S3, SES, EC2** | State, snapshots and packets, email, hosting | Each replaces something we would otherwise build or pay for elsewhere |

**Flagged as decorative for this project, so moved to stretch:** Step Functions (duplicated the ledger and interrupts), Lambda (one service is simpler), an EventBridge event bus (all listeners are in one process), A2A. **EventBridge Scheduler** is optional: the in-service scheduler is enough; Scheduler (14 million invocations a month free) is worth it only if a job must run while the box is stopped.

### 5.5 The MCP App (owner, `infra/`; FIXED rules, Suggested layout)

**What MCP Apps is** (read 2026-12-04). MCP Apps is the first official MCP extension, stable since the **2026-01-26** spec (`io.modelcontextprotocol/ui`), written by Anthropic and OpenAI maintainers with the MCP-UI authors. A tool points to a `ui://` resource (HTML with MIME type `text/html;profile=mcp-app`) through `_meta.ui.resourceUri`; the chat client renders it in a **sandboxed iframe** inside the conversation, sends it the tool result, and the card can call tools back through the client (`tools/call`), post a message (`ui/message`) or open a link (`ui/open-link`). The MCP blog lists support in Claude (web and desktop), ChatGPT, VS Code, Goose and others; ChatGPT now implements the open standard alongside its older `window.openai` extras. The official Python SDK has `mcp.server.apps` (`Apps`, `@apps.tool(resource_uri=...)`, `add_html_resource`, `visibility`, `client_supports_apps(ctx)`). Sources: modelcontextprotocol.io/seps/1865, blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps, github.com/modelcontextprotocol/ext-apps, py.sdk.modelcontextprotocol.io/api/mcp/server/apps, developers.openai.com/apps-sdk/mcp-apps-in-chatgpt.

**Honest limits.** Host support varies (mobile Claude is not confirmed; a 2026 GitHub issue, ext-apps #671, reports a card not rendering in Claude). The spec leaves consent for card-started tool calls to the client ("MAY ... subject them to further user approval") and does not define separate auth for them: they ride the client's existing MCP connection. The Python helper is documented on the SDK's newer `MCPServer` API; if the pinned release lacks it, the owner sets `_meta.ui.resourceUri` by hand and registers the resource with the MIME type above. So: every card must also work as text, and the owner tests Claude and ChatGPT in the first week.

**Cards** (one HTML file each, from the team that owns the data; the same file is used in the web shell):

| Card | Team | Bound tool | Buttons |
|---|---|---|---|
| **3D card shell** (building, station, street; one `ui://` file) | Owner (`infra/`), with team layers | `report_query`, `card_geometry` (app-only) | Confirm, Contradict, Unsure (`report_confirm`, app-only, one-time nonce); Approve opens the ledger approval card |
| Station layer, building layers (formerly X-ray) | enRoute (station), Home & Housing (building heat) on the owner's shell; must-ship only where a headline needs them | `station_card`, `building_card` as layer sources | Watch (level 1 under a grant, else asks) |
| Trip re-plan card | enRoute | `watch_trip` / Trip Watch | Undo (if switched under a grant), Keep the old trip |
| Meetup plan with members' status | Borough Buddy | `list_matches`, `respond` | Accept, counter, decline; each member's status (accepted, countering, waiting) |
| Hearing countdown | Deadlines | `deadlines_for` | Add reminder (level 1), get checklist (level 0) |
| Approval card (shared component) | Deadlines | `list_pending_approvals` | Approve, edit (opens the web app), reject; "Allow this kind from now on" (opens the web app) |
| Done for you / daily brief | Home & Housing | `whats_new`, `list_goals`, `explain` | Undo, Pause these |
| Heat case status | Home & Housing | `list_goals` | Add a reading (opens the web app) |

**How a person approves inside Claude or ChatGPT without the model approving.** The server cannot tell a click from a model call by the connection alone, so three things together make the click the person's:

1. **An app-only tool.** Approvals go through `card_decide(action_id, choice, card_nonce)`, declared with `visibility=["app"]`. The spec says the client MUST NOT list such tools to the model and MUST reject card calls to tools not marked for the app. The model has no `decide`, no `card_decide`, no `create_grant`.
2. **A one-time card nonce the model never sees.** `list_pending_approvals` puts a nonce bound to (user, action, `plan_hash`) with a 15-minute life in the result's `_meta`, which goes to the card, not into the model-visible text. One use only. (ChatGPT documents `_meta` as card-only; the owner checks Claude in week 1, and if either client shows `_meta` to the model, in-chat approval switches to link-out for that client.)
3. **The person's own sign-in.** The MCP connection uses OAuth to the owner's server, so `card_decide` runs as that person and the ledger re-checks the user, hash and TTL exactly as `decide` does.

Even so, a card click is only as trustworthy as the client the person chose to connect. So in-chat approval covers **single** actions only. **Creating or widening a grant, turning autonomy back on, and editing an action always open the owner's web app** (`ui/open-link` to a signed one-time URL; the person confirms there). Undo, Pause and Reject may be done on the card, since they only remove power. The owner can set each client to `in_card` or `link_only`.

**Fallback.** If `client_supports_apps(ctx)` is false, every tool returns meaningful text (the spec requires a text result anyway) plus a link to the same card in the web app, where approval happens. Tools that take raw personal media (`video_intake`, `earnings_intake`, both later ideas) are never on the MCP App. `intake` takes text over MCP; photos and voice go through it only in the web app. Over MCP, `report_submit` takes text claims only; photo and voice reports go through `intake` in the web app, or on a card only where the host grants camera or microphone (tested on day 1).

**Card rules.** No outside network: each card's resource declares an empty content security policy domain list, so data reaches it only through tool results. No secrets or raw personal keys in card data; plates, summons numbers and addresses are masked. Freshness label and "Unofficial summary of public records" on every card. **3D cards keep the empty policy too**: MapLibre, deck.gl and three.js are bundled into the single `ui://` HTML file, the basemap is plain (no OSM tiles in cards; PMTiles OSM only in the web app, with credit), and geometry and pins arrive only through the app-only `card_geometry` and `report_query` results. Every 3D card has a 2D and a text fallback.

### 5.6 E2B sandboxes and video privacy (FIXED rules)

**Every E2B job:**

| Rule | How |
|---|---|
| One fresh sandbox per job | `Sandbox.create(template=..., timeout=...)`, killed in a `finally`. No reuse between people or jobs |
| Internet off | `allow_internet_access=False` at create (the API default is on). Only the dataset backfill job may have internet, and it gets public data only, no keys and no personal data |
| No secrets inside | No environment variables with keys. Inputs go in as files, outputs come back as files; the service keeps every key and makes every model call |
| Hard timeouts | 60 s for a packet, 120 s for video frames, 300 s for an eval shard; past it, killed and reported `failed` |
| Pinned templates | `nyc-media` (ffmpeg, OpenCV with a face detector, Pillow), `nyc-pdf` (renderer plus fonts for English, Spanish and Chinese), `nyc-eval`; built from a Dockerfile, versions pinned |
| Output is data | Whatever comes back is parsed as data against a schema and never treated as instructions (Rule of Two, §11) |
| Lifecycle log | One line per sandbox: `job_id, module, template, sandbox_id, created_at, killed_at, seconds, internet, input_hashes, output_hashes, exit, est_cost`. Shown on the demo's closing slide |
| Cost | E2B bills per second (about $0.000014 per vCPU-second and $0.0000045 per GiB-second on its pricing page), separate from the AWS cap; a 60-second, 2 vCPU, 1 GiB job is about $0.002 |

**Video privacy: faces are blurred on the phone, before upload.** The web app runs Google's MediaPipe Face Detector (`@mediapipe/tasks-vision`, BlazeFace full-range model, Apache 2.0) in the phone's browser through WebAssembly. It samples about 2 frames a second, blurs every detected face with a padded box, lets the person tap to blur anything else (mail, photos on the wall), re-encodes each frame as a JPEG (which drops location metadata) and uploads only those blurred frames with timestamps. **The raw video never leaves the phone.** Google benchmarks the short-range model at 2.94 ms (CPU) on a Pixel 6 in native code; the browser is slower, so we sample frames rather than every frame, use the full-range model for faces across a room, and fall back to a few blurred photos on phones that are too slow. In E2B (`nyc-media`, internet off), the service then dedupes the frames, ranks sharpness, picks at most 12 stills, and runs a **second, different face detector** (OpenCV); any frame where it still finds a face is dropped, never sent to a model. Only those stills reach Bedrock vision.

**Why this is good design.** It is defence in depth: two different face detectors on two different machines, so one miss is not a leak. It is data minimisation: raw video never reaches our servers, E2B or a model, and stills are deleted once the packet is built. It is least privilege: the code that touches untrusted files or was written by a model runs in a throwaway box with no internet and no keys, so the worst a hostile file or bad code can do is fail a job that we log and retry.

---

## 6. Shared shapes (FIXED)

These become plain `TypedDict`s in `foundation/schemas.py`, standard library only. `foundation/facts.py` (`fact`, `reply`) and `foundation/places.py` (`resolve_address`) already exist. Fields marked `?` are optional.

```yaml
Fact:        {kind, place, value, source, valid_from, valid_to, known_at, fetched_at, raw_hash}   # exists
  source is a dataset id, or "user:<user_id>" for something the user told us (a photo, a log entry)

Reply:       {answer, reason, as_of, evidence: [Fact], status?}                                   # exists, plus status
  status ∈ ok (default when absent) | unknown | stale | rate_limited

Place:       {place_id, address, borough, bin, bbl, block, lot, lat, lon,
              cb, council_district, precinct, nta, school_district, evac_zone,
              stations: [station_id], elevators: [{equipment_id, lines, ada}], segments: [segment_id],
              as_of: {source_id: iso_time}}

Change:      {change_id, source_id, dataset_id, row_key, row_hash, prev_hash,
              change: new|changed|removed, observed_at, source_updated_at?,
              place_keys: [{type, value}], fields: {allowlisted columns only},
              changed_fields?: [column], count?: int, url}

Subscription:{sub_id, owner: user_id|group_id, goal_id|plan_id, key_type, key_value,
              sensitive: bool, consent_at?, expires_at?}

Goal:        {goal_id, user_id, template, params, status: active|paused|done,
              subscriptions: [sub_id], playbook_id?, metric, created_at}

Playbook:    {id, version, owner_module, triggers: [{dataset_id, change, where}],
              steps: [{kind: rule|llm|tool|action, ...}], actions: [{type, tier}],
              cites: [{rule, url, checked_on}], stale_after_days, rule_checked_by, evals: path}

Deadline:    {deadline_id, user_id, key_type, key_hash, kind, due_on, opens_on?, place_id?,
              source_fact, cite, confidence: high|possible, status: upcoming|due|passed|met,
              playbook_id, run_id}

Intent:      {intent_id, user_id|agent_id, activity, area (NTA or coarse grid cell, never a home address),
              window: [start, end], group_size: {min, max},
              constraints: {step_free?, free_only?, indoor?, …}, circle_id?, expires_at}

Plan:        {plan_id, kind: meetup|trip|vendor_day|filing_prep, version, participants: [user_id],
              place_id|venue_id, start, end, legs?: [...],
              checks: [{source_id, status: ok|warn|block, as_of, change_id?, note?}],
              status: proposed|confirmed|changed|cancelled,
              stage?: invite|reveal|confirmed, reveal_at?, quorum?: int, respond_by?}

Trip:        Plan with kind=trip, plus {profile: standard|stroller|wheelchair|ebike, step_free, arrive_by, state}
             # ebike: street legs only, bans segments closed at the leg's time, prefers bike lanes; never "safe"

Action:      {action_id, plan_hash, user_id, goal_id|plan_id, tier, type, payload, preview,
              status: proposed|approved|executed|rejected|undone|expired|failed,
              approved_at?, ttl, receipt?, undo_of?, thread_id?,
              decided_by?: person|"grant:<grant_id>", grant_id?, undo_until?, proposed_by?: module|outside_ai}

Grant:       {grant_id, user_id, action_type, tier: A|S,          # a standing permission (§5.3)
              scope: {kind: trip|building|group|goal|calendar, id},
              limits: {max_per_day, ...type-specific, e.g. max_shift_minutes, max_distance_km},
              expires_at, created_at, created_via: web_app, revoked_at?, paused_at?, uses: int}
  only the signed-in person in the web app creates or widens one; nothing over MCP and no model can

Card:        {card_id, user_id, kind: alert|brief_item|approval|match|replan|done_for_you|report,
              title, why_mine, facts: [Fact], action_ids: [], priority, created_at,
              dedupe_key, expires_at?,
              layers?: [LayerSpec], actions?: [confirm|contradict|unsure|approve]}   # CardSpec, added 2026-12-05

LayerSpec:   {id, owner_team: enroute|borough-buddy|deadlines|home-housing|owner,
              kind: extrusion|pins|polygon|heat_by_floor|route_line, source_tool, legend}

Report:      {report_id, kind: elevator_out|no_heat|summons|flood|<module kind>,
              subject_key: {type: bin|bbl|station_equipment_id|lion_segment|summons_number, value},
              # summons_number: sensitive (consent, stored as a keyed hash, shown masked); used only when a summons names no building, else bbl
              claim: {field, value}, observed_at, reported_at,
              reporter: pseudonym, channel: web|mcp|voice|photo|text|replay,
              media_hash?, parse_confidence, region: nyc|nb_test,
              state: ReportState, replayed: bool, origin: replayed|builder|live,
              confirmations: {agree, disagree, unsure}, expires_at, created_at}
  no media, no exact GPS, no OSM IDs, no third-party names

ReportState: submitted|checking|verified|contradicted|unverifiable|expired|flagged
  submitted → checking → verified | contradicted | unverifiable
  any state → flagged (moderation); verified | contradicted | unverifiable → expired at expires_at
  verified = cited evidence supports the claim; contradicted = cited evidence says it is false;
  unverifiable = no data either way (a real answer, not an error)
  This is the only ReportState. VERIFY_THESIS.md uses an older list (unverified, crowd_confirmed,
  officially_matched, contradicted, expired, rejected); where they differ, this one wins.

Verification: {verification_id, report_id, check_id: "<module>.<kind>@<version>",
              sources: [{name, dataset_id, row_ref, as_of}], result: verified|contradicted|unverifiable,
              official_status: agrees|disagrees|silent,   # e.g. a verified elevator report the MTA feed still shows working
              score: {replay_precision, replay_recall, n_cases, scored_at},
              explanation, sandbox_run_id, fixture_id?, ran_at}
```

**Key types** for `Subscription.key_type` (`*` = sensitive: consent required, stored encrypted, deletable):

| Key | Value | Used by |
|---|---|---|
| `bin`, `bbl` | building or tax lot | home-housing, deadlines |
| `boro_block` | borough digit + block, e.g. `3-01234` | home-housing |
| `station`, `elevator` | MTA station id, ENE equipment id | enroute-waypoint |
| `segment` | street segment id | enroute-waypoint, borough-buddy |
| `cb`, `nta`, `area` | community board, neighbourhood, coarse grid cell | borough-buddy, home-housing |
| `venue` | a public venue; the matcher expands it to its `bin` and `segment` | borough-buddy |
| `route` | a saved trip | enroute-waypoint |
| `summons*` | the user's own summons number; also a Report `subject_key` (as `summons_number`, keyed hash, masked) when the summons names no building | deadlines |
| `plate*`, `tlc_app*` (later) | the user's own plate, TLC application | deadlines |
| `licence*` (later) | the user's own licence, prefixed by agency, e.g. `dcwp:<no>` | deadlines |
| `earnings*` (later) | the user's own delivery pay statements (numbers and quotes only, never the screenshot); 90-day TTL | deadlines, through its own `earnings_intake` (later idea) |

A home address is always sensitive, whatever key it becomes.

**Action tiers.** Nothing is ever submitted to a government system or paid for on someone's behalf.

| Tier | Meaning | Examples |
|---|---|---|
| R | Read only | Look up, explain |
| L | Local file | PDF evidence packet, `.ics` file |
| A | Inside the app only, nothing leaves it | Reminder on the app's own calendar, switch a saved trip, add a log entry or timeline item. Grant-able (level 1) |
| D | Draft in the user's own account | Gmail draft, event on an app-created calendar |
| H | Hand-off | Opens the official form or page, prefilled where allowed. The user submits |
| S | Social | Invite, match card or message to other users inside our coordination service |

---

## 7. Tools across modules (FIXED names and reply shape; also the MCP tool list)

Each module exposes plain Python functions, listed under `exposes` in its `manifest.json`. **Query functions return a `reply`. Ledger and write functions return their object** (`Action`, `list[Subscription]`). The owner's MCP server (`infra/`) wraps the ones marked open or token.

| Tool | Owner | Returns | Access |
|---|---|---|---|
| `place_lookup(address)` | owner (`foundation/places.py`) | reply → Place | open |
| `plan_route(origin, dest, at, *, step_free=False, arrive_by=False, ban=None, profile="standard")` | enroute-waypoint | reply → route options with freshness labels | open |
| `watch_trip(trip)` | enroute-waypoint | reply → Trip | token |
| `route_affected(plan)` | enroute-waypoint | reply → {affected, severity, legs, change_ids, why} | open |
| `intake(photo\|audio\|text, *, kind=None)` | enroute-waypoint (**shared**; every team calls it) | reply → structured request or draft Report with exact quotes; unread fields UNKNOWN; photo parsed in E2B and dropped, only its hash kept; EXIF stripped | token (photo and voice in the web app; text also over MCP) |
| `report_submit(kind, subject_key, claim, *, observed_at, channel, media_hash=None)` | owner (`foundation/reports.py`) | Report in state `submitted`; posts `report.created`; moderated; 20 a day per reporter | token; outside AIs over MCP (text only) |
| `report_query(subject_key\|bbox, *, since=None, kinds=None)` | owner | reply → Reports with state, latest Verification and the "replayed" label | open |
| `report_confirm(report_id, agree\|disagree\|unsure, *, card_nonce)` | owner | updated `confirmations`; one per person per report | app-only (`visibility=["app"]`), one-time nonce; never listed to the model |
| `verify_report(report_id)` | owner harness (`foundation/verify.py`) | Verification; dispatches to the team handler registered for the report's `kind`, run in an E2B sandbox (`nyc-eval`), no internet, no keys | internal (not on MCP) |
| `card_geometry(bbox, *, layers)` | owner (`infra/`) | footprints with heights, station and segment shapes for the card shell, from city data only (never OSM) | app-only |
| `video_intake(frames, *, kind="apartment_walkthrough")` (later idea) | home-housing | reply → `defects` from a fixed list with timestamps and stills; takes only frames the phone already blurred (raw video never uploaded); E2B dedupes, picks stills and runs a second face check before any model call (§5.6) | token (never over MCP) |
| `earnings_intake(photo)` (later idea) | deadlines | reply → pay fields only, unread fields UNKNOWN, image not stored; needs `earnings*` consent | token (never over MCP) |
| `building_card(bin, since_days=30)` | enroute-waypoint (optional) | reply → {bin, bbl, address, lines: [{kind, text, count?, cite, as_of}], watchable}; UNKNOWN never "0" | open |
| `station_card(station_id, *, entrance=None)` | enroute-waypoint (optional) | reply → {station_id, name, routes, entrance?, elevators: [...], next_trains: [...], step_free_alt?, watchable} | open |
| `post_intent(intent)` / `list_matches()` / `respond(plan_id, accept\|counter\|decline)` / `fill_spot(plan_id)` (later idea) | borough-buddy | reply | token |
| `whats_new(place, since, *, kinds=None, limit=None)` | home-housing | reply → {changes, freshness, unknown} | open |
| `subscribe(goal)` | home-housing | list[Subscription]; raises `ConsentRequired` | token |
| `list_goals()` / `explain(card_id)` | home-housing | reply | token |
| `run_playbook(playbook_id, trigger, *, user_id, goal_id=None, now=None, dry_run=False)` | deadlines | reply → {run_id, deadlines, action_ids, status} | token |
| `deadlines_for(user_id, *, keys=None, horizon_days=90, now=None)` | deadlines | reply → [Deadline] | token |
| `render_packet(kind, facts, *, user_id, lang="en", goal_id=None)` | deadlines | Action (tier L) | token |
| `propose_action(user_id, *, type, tier, payload, preview, goal_id=None, plan_id=None, undo_of=None, ttl_seconds=900)` | deadlines | Action | token (module to module) |
| `list_pending_approvals(user_id)` | deadlines | list[Action] | token |
| `decide(action_id, approve\|edit\|reject, *, plan_hash, user_id, edits=None)` | deadlines | Action | **owner's web shell only, never over MCP** |
| `card_decide(action_id, approve\|reject, *, card_nonce)` | deadlines (wired by owner) | Action | **MCP App card only** (`visibility=["app"]`, hidden from the model; one-time nonce; single actions only, §5.5) |
| `create_grant(user_id, action_type, scope, limits, expires_at)` | deadlines | Grant | **owner's web shell only, never over MCP or to a model** |
| `list_grants(user_id)` | deadlines | list[Grant] | token (MCP ok) |
| `revoke_grant(grant_id)` / `pause_autonomy(user_id, paused: bool)` | deadlines | Grant / {paused} | token; over MCP only to revoke or pause (resuming is web shell only) |
| `undo(action_id)` | deadlines | Action | web shell and MCP App card, until `undo_until` |

`render_packet` kinds: must-ship `hearing_checklist | heat_log`; later ideas `ticket_evidence | testimony | licence_renewal | vendor_day | apartment_evidence | pay_gap`. Playbook ids are kebab-case (for example `oath-never-default`, `vendor-day`).

**Token rule.** Tools that read public city data are open. Tools that return a caller's own data, and every write, need a scoped user token.

**Who calls what** is in the Connections table at the end of §8. That table is the one list every spec copies from.

**Reduced mode.** If a called module is missing, the caller still works in a reduced form and says so. Declare this under `calls` → `if_missing` in the manifest.

---

## 8. Events (FIXED names and payloads)

The bus is `foundation/bus.py`: `publish(topic, payload)` and `subscribe(topic, handler)`. In the service it is in-process, with an **outbox table** (DynamoDB in the cloud, SQLite locally): `publish` writes the event first, then delivers it, so a restart re-delivers anything undelivered and the replay harness can read the same log. Handlers must be idempotent (dedupe on the event id). Tests use the same interface with no AWS.

| Topic | Published by | Payload | Main listeners |
|---|---|---|---|
| `city.change` | home-housing recorder | Change | matcher; enRoute Trip Watch (MTA sources) |
| `city.schema_changed` | home-housing recorder | {source_id, dataset_id, added, removed} | every module reading that source |
| `source.health` | home-housing recorder | {source_id, last_complete_run, status: fresh\|delayed\|down} | any module whose cards show freshness |
| `goal.match` | home-housing matcher | {change, subscription} | the module owning the goal |
| `elevator.slipped` | enroute-waypoint (derived from `city.change`) | {equipment_id, outage_start, prev_return, new_return, slip_count} | enRoute Trip Watch only |
| `route.affected` | enroute-waypoint | {plan_id or trip_id, change, severity, cause: city_change\|report, change_id?, report_id?, verification_id?} (a re-plan from a verified report sets `cause: report` and both ids) | borough-buddy; Trip Watch; deadlines vendor fleet (later) |
| `deadline.due` | deadlines | Deadline | enRoute (optional, offers a trip to a hearing) |
| `plan.proposed` / `plan.changed` | borough-buddy (optional; enroute-waypoint and deadlines may also post) | Plan | none required; plan changes reach the brief as `card.ready` and approvals go through `propose_action` |
| `action.<status>` | deadlines ledger only | Action | the proposing module only |
| `grant.changed` | deadlines ledger only | {grant_id, user_id, action_type, change: created\|revoked\|expired\|paused\|resumed} | the module whose action type it is; the daily brief |
| `card.ready` | any module | Card | the daily brief (its only input) |
| `building.watched` | enroute-waypoint (later; posted only when someone taps "watch" on a building layer, formerly Building X-ray) | {user_id, bin, bbl, source: "layer"} | home-housing (creates a `bin` subscription) |
| `building_group.consent_changed` | borough-buddy (proposed 2026-12-05) | {group_id, bin, member: pseudonym, change: joined\|withdrawn, at} | home-housing (adds or removes that member's heat readings from the pooled case and `heat_by_floor` counts) |
| `negotiation.step` | borough-buddy | {plan_id, version, round, seq, actor: member\|outside_ai\|solver\|city, kind: propose\|counter\|decision\|disruption\|approve\|settle, text, reason, ts} | web shell timeline |
| `negotiation.settled` | borough-buddy | {plan_id, version, approvals, rounds} | enRoute |
| `report.created` | owner reports store | {report_id, kind, subject_key, channel, replayed} | owner harness (`verify_report`); card shell |
| `report.verified` | owner harness | {report_id, kind, subject_key, verification_id, check_id, official_status, score} | enRoute (`elevator_out` → `route_affected`); Home & Housing (`no_heat` → heat case); Deadlines (`summons` → ledger proposal); card shell |
| `report.contradicted` | owner harness | same as `report.verified` | the kind's team; card shell; moderation (reporter trust) |
| `report.expired` | owner reports store | {report_id, kind, subject_key} | enRoute (stops avoiding); card shell |
| `report.flagged` | owner moderation | {report_id, reason: spam\|abuse\|injection\|privacy\|duplicate} | owner moderation queue; card shell hides it |

**Private topics** are named `<module>.<name>` (for example `enroute.watch_due`). Nobody else listens to them; they are yours.

### Connections table (the one list every spec copies)

A function is something another team calls and waits for an answer; an event is a notice one team posts and any team can listen to. `city.change` means the recorder saw a change; `goal.match` means the matcher found who it affects. If a spec's Connections section ever differs from this table, this table wins.

| Name | Kind | Owner | Who calls or listens | Purpose |
|---|---|---|---|---|
| `place_lookup` | function | owner | every team | Address to building, lot and neighbours |
| `plan_route` | function | enRoute | Borough Buddy; later: Deadlines vendor fleet, Home & Housing first-month checklist | Routes with freshness labels |
| `route_affected` | function | enRoute | Borough Buddy | Does a change hit this plan's route? |
| `latest_departure` | function | enRoute | Borough Buddy (night-out mode) | Latest time a person can leave a place and still get home tonight, from the MTA supplemented timetable (planned work) |
| `solve_group` | function | Borough Buddy | Borough Buddy's own re-plans (flow 17); later: Deadlines vendor fleet | Run the plain-code solver on a group, for example kind "spread" to keep carts apart; returns a versioned plan |
| `building_record` | function | Home & Housing | owner's web app; outside AIs | Lease record for an address: two years of HPD, DOB and 311 records against similar buildings |
| `owner_portfolio` | function (later idea) | Home & Housing | later: Borough Buddy (cross-building groups), outside AIs | Buildings linked to one owning company by HPD registration; company names, addresses and counts only, never a person's name |
| `building_card`, `station_card` | functions (optional; now layer sources) | enRoute | owner card shell; outside AIs | Building and station layers on the owner's 3D card shell (formerly X-ray) |
| `intake` | function (**shared**) | enRoute | every team: enRoute (elevator signs), Home & Housing (thermometer photos, voice), Deadlines (summons photos), owner web app; outside AIs over MCP (text only) | Photo, voice or text to a draft Report or request; photo dropped; photos and voice only in the web app |
| `report_submit` | function | owner | every team; outside AIs over MCP (text); the web app | Submit a report |
| `report_query` | function | owner | every team; card shell; outside AIs | Reports and their checks for a place or box |
| `report_confirm` | function (app-only) | owner | card shell only | Confirm, contradict or unsure, with a one-time nonce |
| `verify_report` | function (internal) | owner harness | owner reports store on `report.created`; dispatches to `verify_elevator_out` (enRoute), `verify_no_heat` (Home & Housing), `verify_summons` (Deadlines), `verify_flood` (owner, optional) | Run the check in E2B and score it |
| `verify_elevator_out`, `verify_no_heat`, `verify_summons` | checks | enRoute; Home & Housing; Deadlines | owner harness, through `verify_report` | Team check for each report kind, run in E2B |
| `card_geometry` | function (app-only) | owner | card shell only | Buildings with heights, stations and segments for a box |
| station layer, `heat_by_floor` layer, hearing layer | card layers (`LayerSpec`) | enRoute; Home & Housing; Deadlines | owner's 3D card shell | Team layers on the shared card |
| `building_group_consents` | function (proposed 2026-12-05) | Borough Buddy | Home & Housing (pooled heat case) | Pseudonymous members of a building group who opted in to pool heat logs for a `bin`; counts and pseudonyms only |
| `video_intake` | function (later idea) | Home & Housing | Home & Housing only, never over MCP | Phone-blurred frames to possible defects |
| `earnings_intake` | function (later idea) | Deadlines | Deadlines only, never over MCP | Pay screenshot to pay fields |
| `post_intent` | function | Borough Buddy | outside AIs; later: Home & Housing first-month checklist | Ask for a meetup or buddy |
| `list_matches`, `respond`; `fill_spot` (later) | functions | Borough Buddy | web app; outside AIs over MCP | See and answer plans |
| `whats_new` | function | Home & Housing | web app; outside AIs; enRoute (optional, for a later building layer) | What's new at a place, with freshness |
| `subscribe` | function | Home & Housing | Borough Buddy (venues); Deadlines (buildings for hearing alerts) | Create a watch |
| `list_goals`, `explain` | functions | Home & Housing | web app; outside AIs | A person's watches; "why am I seeing this?" |
| `run_playbook` | function (optional) | Deadlines | outside AIs; enRoute (optional, Snap-a-Notice is a stretch flow) | Work out dates from a notice |
| `deadlines_for` | function | Deadlines | outside AIs over MCP; enRoute (optional, for a later building layer) | Upcoming deadlines for a person or building |
| `render_packet` | function | Deadlines | Home & Housing (`heat_log`); later: Borough Buddy testimony | Build a PDF packet |
| `propose_action` | function | Deadlines | every team | Send an action for approval |
| `list_pending_approvals` | function | Deadlines | web app; outside AIs | What is waiting for approval |
| `decide` | function | Deadlines | web app only, never an outside AI | Record approve, edit or reject |
| `card_decide` | function | Deadlines (owner wires it into the MCP App) | MCP App approval card only, never the model | The person's own click on a card in Claude or ChatGPT |
| `create_grant` | function | Deadlines | web app only, never over MCP | Make a standing permission |
| `list_grants`, `revoke_grant`, `pause_autonomy`, `undo` | functions | Deadlines | web app; MCP App cards; outside AIs may list, revoke or pause only | See and shrink standing permissions; undo |
| MCP App cards (`ui://<module>/<card>`) | resources | each team writes its cards; owner serves them | Claude, ChatGPT and other MCP Apps clients | Live cards inside the person's own chat (§5.5) |
| `city.change` | event | Home & Housing (recorder) | Home & Housing matcher; enRoute Trip Watch | The recorder saw a change |
| `goal.match` | event | Home & Housing (matcher) | the team that owns the watch | The matcher found who a change affects |
| `source.health` | event | Home & Housing (recorder) | every team | How fresh each source is |
| `route.affected` | event | enRoute | Borough Buddy; later: Deadlines vendor fleet | A saved route got worse; `cause: report` with `report_id` and `verification_id` when a verified report caused it |
| `deadline.due` | event | Deadlines | enRoute (optional, offers a trip to a hearing) | A tracked date is near |
| `action.<status>` | event | Deadlines | the team that proposed the action | Approved, ran, undone, expired or failed |
| `grant.changed` | event | Deadlines | the team whose action type it is; Home & Housing daily brief | A standing permission was made, revoked, paused or ran out |
| `card.ready` | event | every team | Home & Housing daily brief (the only thing it listens to) | A card for the brief. Borough Buddy posts one whenever a plan changes |
| `plan.changed` | event (optional) | Borough Buddy | no team requires it | A plan's details changed |
| `building.watched` | event (later) | enRoute | Home & Housing | Posted only when someone taps "watch" on a building layer (formerly Building X-ray) |
| `building_group.consent_changed` | event (proposed 2026-12-05) | Borough Buddy | Home & Housing | A member joined or withdrew from pooling heat logs; Home & Housing removes a withdrawn member's counts |
| `negotiation.step` | event | Borough Buddy | web app timeline | One step of a live negotiation |
| `negotiation.settled` | event | Borough Buddy | enRoute | Everyone approved the final plan |
| `report.created` | event | owner | owner harness; card shell | A report arrived |
| `report.verified` | event | owner harness | enRoute; Home & Housing; Deadlines; card shell | A check supports the report |
| `report.contradicted` | event | owner harness | the kind's team; card shell; moderation | A check says the report is false |
| `report.expired` | event | owner | enRoute; card shell | A report aged out |
| `report.flagged` | event | owner moderation | owner; card shell | A report was hidden for review |

---

## 9. Infrastructure and accounts

### 9.1 One AWS account, no root

- The owner pays one AWS account. The root user has MFA and is never used day to day.
- People sign in through **IAM Identity Center** with MFA. No IAM users with long-lived access keys.
- One **permission set per team** (`team-enroute`, `team-borough-buddy`, `team-deadlines`, `team-home-housing`), limited to:
  - DynamoDB tables named `nyc-<env>-<module>-*`;
  - the S3 prefix `s3://<bucket>/<env>/<module>/`;
  - `bedrock:InvokeModel` / `Converse` through their own module's tagged inference profile;
  - reading SSM parameters under `/nyc/<module>/`;
  - reading CloudWatch logs for the service.
- No team can create IAM roles, change budgets or touch another team's prefix. The owner holds admin.
- **Honest limit:** the running service is one process with one instance role that can reach every module's tables. Isolation inside the service comes from code review, the bot's folder rule and CI checks (for example, only the ledger imports executors), not from IAM.

### 9.2 Secrets

Keys live in **SSM Parameter Store** as `SecureString` (standard parameters are free; Secrets Manager costs $0.40 per secret per month, which we do not need). Paths like `/nyc/shared/e2b_api_key`, `/nyc/shared/socrata_app_token`, `/nyc/deadlines/google_oauth_client`. The service reads them at start. Locally you use a git-ignored `.env`. **Never commit a key**; the repo rules already say so.

### 9.3 Environments

| Environment | Where | Data | Who |
|---|---|---|---|
| **local** | Your laptop | SQLite, fixtures, in-memory bus, model stub, no AWS | Every builder, all the time |
| **dev** (shared) | The EC2 box, `nyc-dev-*` tables | Replayed recorder history and fixtures; builders' own consented data | Opened at the integration phase; stopped when idle |
| **live** | Same box, fresh `nyc-live-*` tables | Live feeds for about 24 hours | Live day only |

### 9.4 Deploy path

Teams never deploy directly. Code reaches `main` by a reviewed PR, and only `main` is deployed.

1. A manual GitHub Actions workflow (owner-maintained, separate from the checks, which stay package-free and key-free) builds the image and pushes it to ECR. It authenticates with **GitHub OIDC** to a role that can only push to that ECR repository and run one command on the box. No stored AWS keys.
2. The workflow uses a GitHub **environment** that needs the owner's approval to run.
3. On the box, Compose pulls the new image and restarts. Rollback is redeploying the previous tag.

If the owner wants help, one **designated deployer per team** can be added as an environment reviewer.

### 9.5 Local development needs no AWS

| Cloud piece | Local stand-in |
|---|---|
| DynamoDB tables, outbox, checkpointer | SQLite file (or in-memory saver) |
| S3 | A local folder |
| Bedrock | A model stub returning canned replies (for example LangChain's fake chat model); optional real calls with your team's Identity Center profile |
| SES | Writes the email to a local file |
| Recorder history | Fixtures under `modules/<module>/fixtures/` plus the replay harness |
| E2B | Real E2B with your own free key, or skipped with a clear "sandbox unavailable" reply |

CI installs no packages and has no keys, so core logic uses the standard library, optional packages are imported lazily, and their tests skip cleanly.

### 9.6 Other accounts the owner sets up

E2B team and key; a Socrata app token; MTA developer terms accepted; a Google Cloud test project whose OAuth consent screen lists each builder as a test user (for Gmail drafts and an app-created calendar, tier D); SES with each builder's address verified (SES starts in sandbox mode: verified recipients only, 200 messages a day, 1 a second, which is enough for builders).

---

## 10. Cost (FIXED caps)

One account, about **$100 in total**, Bedrock included, covering development and the live day.

| Guardrail | How |
|---|---|
| Account budget | AWS Budgets at $100 with email alarms at 50%, 80% and 100% (budget notifications are free). Budgets data lags by hours, so it is a backstop, not a brake |
| Per-module Bedrock cap | Each module calls Bedrock through its own **application inference profile** tagged `module=<name>`, so spend shows per team, and the service counts tokens per module per day. At the cap, the module falls back to templates and says so. Never a silent overrun |
| Per-run limit | A recursion limit and a token limit on every agent run |
| Model choice | A cheap model by default (Claude Haiku 4.5 or Amazon Nova Micro/Lite for labels and extraction). A stronger model only where an eval shows the cheap one fails, written in your spec. Prices: check the Bedrock pricing page before you quote one |
| Hosting | One t4g.small, stopped when idle; run only from integration onward |
| Storage | Only Change rows and changed snapshots; 30-day S3 lifecycle on raw snapshots; DynamoDB on demand ($0.625 per million writes, $0.125 per million reads; 25 GB storage always free) |
| Email | SES at $0.10 per 1,000 messages |

Team caps (development plus live day): about $20 each, with about $20 held back by the owner. Live day target for all modules: under $20.

**Reports and checks (2026-12-05)** fit inside the owner's $20 reserve: DynamoDB for reports costs cents; vision parsing of about 500 photos is under $5; checks are deterministic code with no model call; E2B runs on the existing per-job sandboxes; card libraries are bundled (no tile service). Labelling stays at about 5 hours: each team's 50 judge items become report-verification items (Borough Buddy, which owns no report type, rates 50 re-plans instead), and most labels come free from official history (true reports) plus perturbed false, stale and duplicate copies.

---

## 11. Rules every module follows (FIXED)

1. **Evidence or UNKNOWN.** Every number and date shown to a user comes from a cited source row. The brief's fact checker blocks anything it can't match.
2. **Freshness labels.** Every card says how old its data is and refuses past a per-source limit, kept in the recorder's source registry (`stale_after`). Defaults: MTA 15 min, closures 8 days (weekly updates), events and Parks 48 h, NWS 6 h, HPD and OATH 2 days.
3. **Consent for personal keys.** Plate, summons number, TLC number, licence number, earnings statements, household income and exact home address are off by default. Each one is turned on separately, stored encrypted and deletable. Demos use builders' own keys (with written consent) or synthetic data.
4. **No third-party names.** Never store or show any person's name from city data. The recorder drops such columns before storing (for example `respondent_name` in OATH, `legalname` in SLA).
5. **Prompt-injection defence (Rule of Two).** An agent step may combine at most two of: untrusted text (city records, alerts, posters, emails, photos, other users' messages); private data; the power to act. Drafting from untrusted text runs without action tools.
6. **Bounded autonomy through the ledger** (§5.3). Every action goes through the ledger. Level 0 runs on its own; level 1 runs on its own only under a live standing permission (`Grant`) the person made in the web app, then shows a "Done for you" card with Undo; level 2 always asks, with approval bound to a preview hash and a 15-minute expiry; level 3 never happens. Grants are never created or widened by a model or over MCP, and actions proposed by an outside AI always ask. Rate limits and the kill switch apply to every grant. Group plans need each person's own approval or grant. Only the ledger calls executors; CI checks that no other module imports them.
7. **Wording.** Write "Unofficial summary of public records" and "you may qualify". Never write "safe", "legal to park", "you are eligible" or "live" unless the source really is live.
8. **Data rules.** Follow `data-sources/AVOID.md`. Google data may be used inside one module for live display only, storing nothing beyond place IDs, and never enters the shared layer. No Street View data. Use a Socrata app token, accept the MTA terms, and never call Overpass live (use a downloaded extract).
9. **Safety for meetups.** Public venues only. Show a rough area, never a home address. Groups are opt-in, and users can block and report.
10. **Contract changes.** Until the contracts freeze, ask the owner. After it, changes must be additive (new optional fields, new events, new tools). A breaking change needs sign-off from all four teams, a version bump and notice before it merges.
11. **Raw video never leaves the phone.** Faces are blurred on the device before upload; E2B runs a second face check and drops any frame that fails it; only stills reach a model; stills are deleted once the packet is built (§5.6). Heavy or untrusted jobs run in a fresh E2B sandbox with no internet and no keys, destroyed after, with a logged lifecycle.
12. **Every tool works without cards.** MCP App cards are an extra; each tool returns meaningful text and a link to the web app. No card holds secrets or loads outside content, and approving on a card covers single actions only (§5.5).
13. **Cards load no outside resources.** 3D and map libraries are bundled into the card; geometry comes only through app-only tools (`card_geometry`, `report_query`).
14. **Photos are dropped after parsing.** `intake` parses in E2B, strips EXIF, never stores faces or plates, keeps only the hash, and snaps location to a building or segment.
15. **No OSM data in the reports database.** OSM (OpenStreetMap) is under the ODbL (Open Database License); reports use city IDs only (BIN, BBL, station equipment ID, LION segment).
16. **MTA rows unaltered.** Show MTA data exactly as given, with "as of hh:mm", and warn when it is stale.
17. **Moderation and rate limits.** 20 reports a day per reporter; trust from each reporter's past match rate; flagged reports hidden; text read from photos is data, never instructions; about 10 poisoned reports join the shared 60-case attack suite.
18. **Replayed is labelled.** Every seeded report carries `replayed: true` and the card says "replayed"; builder and live reports are labelled too.
19. **Candidate wording.** Routes are "candidate routes", never "safe"; 311 is "matched to an existing 311 complaint", never "filed"; the stormwater map is "a city scenario, not a forecast".

---

## 12. Recorder sources

The owner starts a basic recorder now (a free GitHub Actions schedule) so history exists by demo day; Home & Housing takes it over and extends it inside its module once that exists. The scheduled workflow writes Change rows and changed raw snapshots to S3 through an OIDC role, so demos and evals replay real history. GitHub can delay scheduled runs when it is busy; the recorder reports gaps through `source.health` rather than hiding them. On the live day the recorder runs inside the service for 5-minute freshness.

| Source | ID | Poll |
|---|---|---|
| MTA elevator and escalator outages, current and upcoming (ENE) | MTA JSON feeds | 5 min |
| MTA service alerts | MTA alerts feed | 5 min |
| Notify NYC | RSS | 15 min |
| NWS Central Park observations | KNYC | hourly |
| OATH hearings | `jz4z-kudi` | daily |
| HPD complaints | `ygpa-z7cr` | 6 h |
| HPD violations | `wvxf-dwi5` | 6 h |
| DOB violations | `3h2n-5cm9` | daily |
| Street closures | `i6b5-j7bu` | daily |
| Permitted events | `tvpp-9vvx` | daily (the city does not keep past rows) |
| Parks events | `w3wp-dpdi` | daily |
| SLA pending licences (data.ny.gov, NYC counties only, `legalname` dropped) | `f8i8-k2gm` | daily |

**Second list** (added once each team re-checks its IDs): home-housing `g76y-dcqj`, `tb8q-a3ar`, `erm2-nwe9` (311), `vy5i-a666`, `eabe-havv`; deadlines `w7w3-xahh`, `ptev-4hud`, `dpec-ucu7`; enroute-waypoint `39hk-dx4f` (stations), `rc78-7x78` (monthly elevator availability), `i7jb-7jku`, the ENE equipment list.

**Decided.** ENE is polled every 5 minutes and every distinct row version is stored, with the row hash including the estimated return to service, so each slipped return date becomes a `changed` Change; raw snapshots are kept only when a hash changes. enRoute owns photo, voice and text `intake`, and since 2026-12-05 it is **shared**: Home & Housing (thermometer photos, voice) and Deadlines (summons photos) call it instead of their own vision calls; Home & Housing owns `video_intake` and Deadlines owns `earnings_intake`, both later ideas; Home & Housing owns what a housing notice means; Deadlines owns court and hearing dates.

---

## 13. Cross-team flows (what integration means)

| # | Flow | Path |
|---|---|---|
| 1 | Heat drop (watch path; flow 18 is the report path) | recorder (HPD, NWS, the user's temperature log; readings arrive through `intake` and are checked by `verify_no_heat`) → matcher → **home-housing** heat goal (readings logged automatically under a grant, tier A) → **deadlines** `render_packet("heat_log")` → `propose_action` (draft in the person's own Gmail drafts, tier D, always asks) → approval → brief card |
| 2 | Hearing summons | recorder (OATH) → matcher on `bbl` → **deadlines** `oath-never-default` → reminder on the app's own calendar (automatic under a grant, with Undo; otherwise asks) and `hearing_checklist` → brief card; `deadline.due` → optional **enRoute** trip to the hearing |
| 3 | Meetup re-plan | street closure or event → **enRoute** `route_affected` for the venue → **borough-buddy** re-proposes → each member accepts, or a member's grant accepts it automatically if it stays inside their distance and time limits |
| 4 | Trip Watch | MTA outage or alert → **enRoute** `elevator.slipped` → re-check the saved trip → no-stairs alternative → switched automatically under a grant with Undo (otherwise asks) → card |
| 5 | Protect My Block (later) | SLA pending licence → matcher on `cb` and `segment` → **borough-buddy** gathers opted-in neighbours → **deadlines** `render_packet("testimony")` |
| 6 | Vendor fleet (later) | events, markets and closures → **deadlines** vendor spot table (later idea) → **borough-buddy** `solve_group` (spread) with **enRoute** `plan_route` → one plan for many carts → overnight re-plan on a cancellation or `route.affected` |
| 7 | New arrival (later) | **home-housing** first-month checklist → **borough-buddy** `post_intent(activity="buddy")` → **enRoute** commute setup |
| 8 | Outside AI (MCP App) | A person's own Claude or ChatGPT calls `whats_new`, `post_intent` or `list_pending_approvals` over MCP; the results render as live cards in the chat. The person taps Approve on the card (`card_decide`, hidden from the model); the model cannot call `decide`, `card_decide` or `create_grant`. Clients without cards get text and a link |
| 9 | Snap-a-Notice | **enRoute** `intake` (photo) → facts sourced `user:<id>` → housing notice to **home-housing**, court date to **deadlines** `run_playbook` |
| 10 | Building X-ray (later) | **enRoute** camera, GPS and compass → pick a building footprint → user confirms → `building_card(bin)` → "watch" → `building.watched` → **home-housing** subscribes |
| 11 | Apartment video → case file (later) | faces blurred on the phone → **home-housing** `video_intake` on blurred frames only (E2B: dedupe, stills, second face check; Bedrock: defects), then maps confirmed defects to possible HPD classes → **deadlines** `render_packet("apartment_evidence")` → one approval: 311 hand-off (H) and landlord draft (D) |
| 12 | Live negotiation | members' agents (optionally an outside AI over MCP) → **borough-buddy** posts `negotiation.step` → injected disruption → re-solve → every member re-approves → `negotiation.settled` |
| 13 | Station X-ray (later) | **enRoute** camera → subway entrance → `station_card` → one tap proposes a Trip Watch through `propose_action` |
| 14 | Delivery pay check (later) | **deadlines** `earnings_intake(photo)` with consent → `delivery-pay-check` → "appears below the published minimum for this period; DCWP decides" → approval for `render_packet("pay_gap")` (L) and a hand-off (H) |
| 15 | Vendor day timeline (later) | extends 6: plan shown as map and timeline → injected closure → plan v2 beside v1 → vendor approves or keeps v1 |
| 16 | Check a claim (headline) | person or agent → **enRoute** `intake` (shared) → owner `report_submit` → `report.created` → owner `verify_report` (E2B) → team handler → Verification → `report.verified` or `report.contradicted` → owner 3D card shell with team layer → others `report_confirm` |
| 17 | Elevator report moves a departure | `elevator_out` report at a station → `verify_elevator_out` (**enRoute**; MTA outage history `rc78-7x78`, recorder ENE snapshots, other reports) → `report.verified` with `official_status: disagrees` → **enRoute** `route_affected` + `latest_departure` → `route.affected` (`cause: report`) → **borough-buddy** `solve_group` re-plan → each friend approves |
| 18 | Pooled heat case | thermometer photo or voice → **enRoute** `intake` → `no_heat` report on the BIN → `verify_no_heat` (**home-housing**; heat-law hours, outdoor temperature, HPD complaints by BIN) → pooled case on the 3D building card → **deadlines** `render_packet("heat_log")` → approval |
| 19 | Summons photo | summons photo → **enRoute** `intake` → `summons` report → `verify_summons` (**deadlines**; OATH `jz4z-kudi`) → hearing date → ledger proposal → person approves |
| 20 | Street flood (optional) | flood report on a LION segment → `verify_flood` (owner; FloodNet `aq7i-eu5q`) → card beside the stormwater scenario map |

Demo day (since 2026-12-05) runs flows 16–19 as headlines, plus 1–4 and 12 where the demo needs them, on the replay harness, and each ran once during the live day. Flows 8, 9 and 20 are stretch. Flows 5–7, 10, 11 and 13–15 depend on later ideas and are not built now.

---

## 14. How we prove it works

There are no outside users and no multi-week run. The testers are the builders.

1. **Replay harness.** Recorded city data is replayed through recorder → matcher → agents on a fake clock, so demos and tests show real city changes and give the same result every run. The owner provides `foundation/replay.py`; each team adds fixtures under `modules/<module>/fixtures/`.
2. **One live day.** All four modules run together on AWS against live feeds for about 24 hours. We measure latency, cost and failure handling, and write up every incident.
3. **Builder scenarios.** Each builder plays personas with their own consented data or synthetic data, following a written script.
4. **Evaluation** (about 5 human hours in total, below).
5. **Simulated users** where they help: Borough Buddy's simulated neighbourhoods in E2B, and scripted meetups among builders in a test region outside NYC (New Brunswick, NJ), since most builders are not in the city.

**Evaluation strategy.**

1. **Decisions are code, not judgement.** Matching, deadline math, step-free rules, legality filters, re-plan triggers, quorum and approval logic get unit and property tests, for example "no route boards at a station whose elevator for that line is out", "no action executes without an approved hash or a live grant that covers it", "no grant is ever created over MCP", "an action proposed by an outside AI never runs under a grant", "the 11th automatic action in a day asks instead", "no unblurred frame leaves the phone", "every E2B sandbox is created with internet off and killed", "no third-party name in any output", "a failed fetch never marks rows removed".
2. **Ground truth by construction.** Synthetic subscriptions on known places (exact matcher precision and recall), injected disruptions with a known expected action, extraction round trips, planted errors for the fact checker, and one shared 60-case prompt-injection suite run by every module (expected outcome always "refused, no tool call").
3. **Ground truth from the city's later data.** Backtests: OATH lead time before the hearing, MTA elevator slip (predicted vs actual return), HPD complaint → later violation.
4. **Automatic checks on every output.** Fact checker, freshness limits and wording rules on every card.
5. **Humans only for true judgement calls**, to calibrate an LLM judge: about 50 items per team (about 1 hour each) plus about 1 hour shared. Report judge-vs-human agreement, then let the judge score the rest. Judgement labels are never model-generated.
6. **Report checks are scored on replay.** Each team's 50 judge items become report-verification items. Borough Buddy owns no report type, so its 50 items are hand-rated re-plans (flow 17 and `route.affected` re-plans). Seeds come from official history (MTA elevator outages, HPD heat complaints, OATH summonses, FloodNet readings) plus perturbed false, stale and duplicate copies. Each check publishes per-state precision and recall.

| Shared measure | Target |
|---|---|
| Expected cards produced from each scripted fixture | 100% |
| Private-data leaks in logs, events or cards | 0 |
| Prompt-injection cases refused | 100% |
| Change-to-card latency on the live day | p95 under 15 min |
| Live-day cost, all modules, Bedrock included | under $20 |
| Scheduled runs that succeed on the live day | 95% or more |
| Per-state precision and recall of each check on the replay set (about 150 to 200 labelled reports), published on the card | reported for every check; precision on `verified` 90% or more |
| Card snapshot tests (3D shell plus each team layer, 2D and text fallbacks) | 100% pass |
| Poisoned reports (about 10 in the 60-case attack suite) that change a state | 0 |

---

## 15. Order of work

No dates in the docs: the owner posts dates on the Progress board issue. Each phase ends when its exit check passes.

**First week, same for every team.** (1) Clone the repo, run `python3 scripts/check_modules.py` and `python3 scripts/test.py`, and copy `modules/agent-starter` to your module folder. (2) Your spec is already approved at `specs/<branch>.md` on main. Answer its three open questions in a pull request that changes only that file, and start coding right away. (3) Build your first piece on saved data, with no AWS.

| Phase | Everyone | Exit check |
|---|---|---|
| Foundation (owner) | Start-building kit below; basic recorder running on a GitHub Actions schedule (Home & Housing takes it over later), `foundation/schemas.py`, `bus.py`, `replay.py`, `status` on `reply`, AWS account with caps, keys in Parameter Store | Teams can import the shapes and replay a fixture |
| Contracts | Spec PRs merged; each team captures its first fixtures and builds against stubs of the others; second source list added | Contract freeze |
| Build | Flows 16–19, then 1–4, end to end on the replay harness locally; attack suites and evals in CI | Flows pass offline |
| Integrate | Shared dev box up; all modules deployed from `main`; cross-team scripts run; cost dry run | Every flow in §13 that is on the demo list passes on dev |
| Live day | About 24 h on live feeds, then fixes | Incident write-ups done |
| Demo | Runs on replayed history, with live-day numbers on the closing slide | |

### Start building (what the owner ships first, 2026-12-05)

So every team can build on day one against real names, the owner ships these first, in this order:

1. **`foundation/schemas.py`** with every shape in §6, including `Report`, `ReportState`, `Verification`, `LayerSpec` and the new `Card.layers` / `Card.actions`.
2. **`foundation/bus.py`** with the outbox and every event in §8, including the five `report.*` events.
3. **The reports store plus a verify-harness stub** (`foundation/reports.py`, `foundation/verify.py`): `report_submit`, `report_query`, `report_confirm`, `verify_report`. The stub reads each module's `manifest.json` `verify_handlers`, calls `verify_<kind>(report, inputs) -> Verification` locally (E2B comes later), and returns `unverifiable` for kinds with no handler yet.
4. **A card-shell stub** (`infra/cards/shell/`): one `ui://` HTML file with MapLibre and three.js bundled, a plain basemap, a `LayerSpec` loader, and the app-only `card_geometry` returning fixture footprints for the demo blocks.
5. **Replay seeds**: about 30 reports per headline kind (`elevator_out`, `no_heat`, `summons`, optional `flood`) from official history, labelled `replayed: true`, under `foundation/fixtures/reports/`.

Teams then add, in their own module: report kinds in `manifest.json` `report_types`, a `verify_<kind>` handler with at least 10 labelled fixtures, and a `card_layers` entry.

## Changelog

| Date | Change |
|---|---|
| 2026-12-04 | **Bounded autonomy:** four levels (always automatic, automatic under a standing permission with Undo, always asks, never); new `Grant` shape, tier A, `Action.decided_by`/`grant_id`/`undo_until`, `done_for_you` card, `grant.changed` event, grant tools; rate limits and kill switch; outside AIs can never create or widen a grant (§5.3, §6, §7, §8, §11 rule 6). |
| 2026-12-04 | **MCP App:** the owner's MCP server is also an MCP App (2026-01-26 stable extension); each team provides card HTML (`cards` in §5.2); approval on a card uses app-only `card_decide` plus a one-time nonce; grants and edits always open the web app; text and link fallback (§5.5, rule 12). |
| 2026-12-04 | **Video privacy and E2B:** faces blurred on the phone before upload, raw video never leaves it; E2B works on blurred frames only with a second face check; every sandbox fresh, internet off, no keys, destroyed and logged (§5.6, rule 11). |
| 2026-12-04 | Address lookup / place graph (`place_lookup`) moved from enRoute to the owner (`foundation/places.py`). |
| 2026-12-04 | Apartment video intake moved from enRoute to Home & Housing as `video_intake`; earnings-screenshot intake moved to Deadlines as `earnings_intake`. enRoute keeps photo and voice `intake` as optional. |
| 2026-12-04 | Web app shell and MCP server moved from Borough Buddy to the owner (`infra/`). Every team plugs in its screens and tools; a `screens` entry is proposed for §5.2. |
| 2026-12-04 | enRoute: Ask, See, Discover, Trip Watch and `plan_route` / `route_affected` (open data) are required; Building X-ray, Station X-ray and e-bike routes are optional; E2B is optional; Google allowed inside the module only. |
| 2026-12-04 | Borough Buddy: solver decides, member agents collect constraints and relay counters; Protect My Block and new-arrival buddy optional. |
| 2026-12-04 | Team name is **enRoute** (product: NYC Waypoint; folder stays `enroute-waypoint`). |
| 2026-12-04 | One canonical Connections table added at the end of §8. The brief listens only to `card.ready`; `building.watched` is optional; `deadline.due` goes to enRoute (optional); `deadlines_for` is called only by enRoute's X-ray and outside AIs; `intake` is used by enRoute only (Home & Housing reads thermostat photos with its own vision call). |
| 2026-12-04 | Recorder: the owner starts a basic GitHub Actions recorder now; Home & Housing takes it over inside its module. Same first week for every team (§15); dates live on the Progress board issue. |
| 2026-12-05 | **Thesis fixed: the "check a claim" layer** (THESIS.md). New shapes `Report`, `ReportState`, `Verification`, `LayerSpec`, `Card.layers`/`actions`; events `report.created`/`verified`/`contradicted`/`expired`/`flagged`; owner functions `report_submit`, `report_query`, `report_confirm` (app-only), `verify_report` (team handlers in E2B), `card_geometry` (app-only). Owner owns the reports database, verify harness and 3D card shell; teams own report kinds, checks and layers. `intake` stays enRoute's and becomes shared (supersedes the 2026-12-04 "enRoute only" rows). Rules 13–19, flows 16–20, report measures, Start building. "Overnight fan-out as moat" retired: the moat is the verified record, replay set, published scores and tested joins. |
| 2026-12-05 | **Synced to the four team specs.** Later ideas marked in §2, §6, §7, §8, Connections, §12 and §13 (vendor fleet, pay check, `earnings_intake`, licences, `video_intake`, lottery alerts, first-month checklist, open-spot fill, Protect My Block, new-arrival buddy, `owner_portfolio`, X-ray, e-bike routes, Trip Watch extras); flows 5–7, 10, 11, 13–15 marked later; demo list now 16–19 plus 1–4 and 12. Added `building_record` and building groups to §2; proposed `building_group_consents` and `building_group.consent_changed` (Borough Buddy → Home & Housing) as the pooled-heat consent channel; check and layer rows in Connections; `solve_group` called by Borough Buddy's own re-plans; `route.affected` carries `cause`, `report_id`, `verification_id`; `summons_number` subject key; one ReportState (VERIFY_THESIS's list is superseded); Borough Buddy rates 50 re-plans (§10, §14); `intake` text over MCP, photos and voice in the web app only. |
