# Spec

Module: borough-buddy

Team: Borough Buddy · branch `borough-buddy`

> **How to use this file (updated 2026-12-05).** Read it once (about 8 minutes); unfamiliar words are in the glossary. This file is already your approved spec, at `specs/borough-buddy.md` on main (your PR #6 was approved and merged, then updated with the shared plan). To change anything, including your answers to the three open design questions, open a pull request that changes only that file. Your code changes only `modules/borough-buddy/`. This file overrides the 2026-12-04 focus and the [details file](../plan/appendix/borough-buddy-details.md). The plan every team shares is "check a claim" ([THESIS.md](../plan/THESIS.md)); exact names and shapes are in [SHARED.md](../plan/SHARED.md), which wins.

## What we are building

*Your idea, in your words (lightly edited only where the shared plan decided something):*

Borough Buddy helps NYC renters aged 22 to 35 make friends with people who live a short walk away. A person signs up, adds their interests, free times and rough neighborhood, and the app puts them in a small group of 4 to 6 compatible neighbors. It then picks a free public place nearby (a park, plaza, library or public space), suggests a time that works for everyone, collects RSVPs and opens a group chat. After the meetup each person gives private feedback, and groups that click are offered another meetup.

For the capstone we build and demo in one test region (New Brunswick, NJ), with a catalog of checked venues and a demo going from sign-up to a confirmed meetup and a follow-up suggestion. East Village is the first NYC neighborhood after the capstone. Matching, scheduling and venue ranking are plain rules that give the same answer every time; an AI model only writes friendly messages.

Privacy and consent: home locations, full availability, ages, block lists and feedback never leave our backend. Only public venue locations are shown. Nobody is put in a group, RSVP'd or messaged without opting in, and the app never accepts an invitation on someone's behalf. The demo uses builders and made-up residents only.

Not included: payments, ads, landlord tools, public profiles, direct messages between strangers, or coverage beyond one neighborhood.

### What the shared plan adds

Every team builds one shared idea: **check a claim**. A person reports something about the city ("the elevator at this station is out"). The owner's harness checks it in a sandbox (a locked-down throwaway computer) against official data and its history, and shows the result on a shared card. A checked report then changes what the agents do.

Borough Buddy owns no report type and writes no check. You are where a checked report becomes a group decision. Each member has an AI helper (a "member agent") that turns "busy until 3" into a limit and relays counters; a plain-code solver decides and says why. When enRoute posts `route.affected`, including after a verified elevator report, the solver re-plans and every member re-approves. Neighbours in one building can also agree together to pool their heat logs, so Home & Housing can check a "no heat" report for the whole building.

## Sponsor tools

- **LangChain Deep Agents:** member agents and the message writer. It pauses for approval before sending and sees only group interests, shared time slots and public venues.
- **E2B:** simulated neighbourhoods of hundreds of made-up residents in a sandbox with no internet and no keys.
- **AWS Bedrock:** every model call, labelled with our module name so the owner sees our cost.

## Data sources

| Source | What it gives us |
|---|---|
| [OpenStreetMap New Jersey extract](https://download.geofabrik.de/north-america/us/new-jersey.html) | Test-region parks, libraries and plazas |
| [National Weather Service](https://www.weather.gov/documentation/services-web-api) | Forecast for the meetup hour |
| NYC [parks](https://www.arcgis.com/home/item.html?id=aa0d71a384f5434baa321e24a2f81ad2), [plazas](https://data.cityofnewyork.us/d/k5k6-6jex), [public spaces](https://data.cityofnewyork.us/d/rvih-nhyn), [gardens](https://data.cityofnewyork.us/d/p78i-pat6), [libraries](https://data.cityofnewyork.us/d/feuq-due4), [Parks events](https://data.cityofnewyork.us/d/w3wp-dpdi), [neighborhoods](https://data.cityofnewyork.us/d/9nt8-h7nd) | NYC venues, for replay tests and after the capstone |
| [FloodNet](https://data.cityofnewyork.us/d/aq7i-eu5q) (later), [Google Places](https://developers.google.com/maps/documentation/places/web-service) (optional, inside our module only) | Rain plan; opening hours |

## Demo story

Our part of the shared demo ([INTEGRATION.md](../plan/INTEGRATION.md) §1, 0:25 to 1:15, with enRoute). It runs on replayed NYC data, the one place the real enRoute link is shown.

1. Six friends have a night-out plan at version 2. Dana needs step-free access. Four builders' phones show on a big-screen timeline.
2. A replayed rider report and a builder's photo say an elevator on Dana's route is out. The MTA row, unaltered, says "working, as of 22:38". The check returns `verified` with `official_status: disagrees`.
3. enRoute posts `route.affected`. Dana's `latest_departure` moves from 23:52 to 23:31 on a candidate step-free route.
4. The solver re-plans. The group card shows version 3 and each member's status: accepted, countering or waiting.
5. Everyone re-approves version 3; one builder taps Accept on the card in their own Claude. `negotiation.settled` fires.

Fallbacks: text and the web app if the card fails; the negotiation can replay from `negotiation.step`.

## Scope

**Must ship (five):**

1. **The core app** (sign-up, groups, venue and time, RSVPs, chat, feedback, follow-ups) in the New Brunswick test region.
2. **The solver with quorum on plan versions (`solve_group`).** A plan settles only when a quorum approves the same version.
3. **Re-plan on `route.affected`,** including one caused by a verified elevator report, shown on the group card with each member's status.
4. **Building groups** (invited by name) as the consent channel for pooled heat logs.
5. **Simulated neighbourhoods in E2B** to tune matching and test the solver.

**Later ideas:** rain plan and flood card, open-spot fill, Protect My Block, weather check-ins, cross-building owner groups, the new-arrival buddy, NYC neighbourhoods.

**Not doing:** the shovel crew (cut), a report type of our own, NYC-only scenarios in must-ship stories, an AI that decides a plan.

**How we prove it.** You own no report kind, so your 50 hand-rated items are re-plans: did the new plan keep every member's limits and explain itself without leaking? About 10 poisoned inputs (fake counters, injected text in a re-plan reason, a fake `route.affected`) join the shared 60-case attack suite; none may change a plan. Solver tests: no plan settles without matching approvals. Card snapshot tests pass for the group card.

## What makes this more than a chatbot

**A checked report re-plans a group, with quorum.** One rider's elevator report, checked against official data, moves Dana's last departure, and the solver re-plans for six people who each approve the same version.

*Why a chatbot with MCP tools can't do this:* your Claude can speak for you, but it cannot see five other people's private limits, hold one plan that each of them must approve, or tell a checked report from a rumour.

We propose two standing permissions ("grants"): **accept a re-plan inside the person's own limits** (venue moves under 1 km, start moves 30 minutes or less) and **send match cards to a group the person already joined**. Invites to new people always ask.

## Connections

A function is something another team calls and waits for; an event is a notice any team can listen to. Copied from [SHARED.md](../plan/SHARED.md), which wins.

**Other teams use from us**

| Name | Kind | Who uses it |
|---|---|---|
| `post_intent`; `list_matches`, `respond`, `fill_spot` | functions | Home & Housing (optional); web app; outside AIs over MCP |
| `solve_group` | function | Our own re-plans; later: Deadlines' vendor fleet |
| `building_group_consents(bin)`, `building_group.consent_changed` | function, event | Home & Housing (pooled heat case: counts and pseudonyms only) |
| `negotiation.step`, `negotiation.settled` | events | web timeline; enRoute |
| `card.ready`, `plan.changed` (optional) | events | Home & Housing daily brief |

**We use from others**

| Name | Owner | If it's missing |
|---|---|---|
| `route.affected` event, `route_affected`, `latest_departure`, `plan_route` | enRoute | Test-region script posts `route.affected`; members enter their own cut-off |
| `report_query` | owner | Card shows enRoute's reason only |
| `propose_action` | Deadlines | Approvals on our own page |
| `subscribe`, `goal.match`; `owner_portfolio`, `render_packet` (later) | Home & Housing; Deadlines | Poll venues daily; feature hidden |

The building-group consent names above are proposed in SHARED (2026-12-05). Confirm them with Home & Housing in week one.

**The owner provides:** the reports store and checks (`foundation/reports.py`, `foundation/verify.py`), the card shell (`infra/cards/shell/`), the web app, the MCP server, the replay harness and AWS.

## Five rules that matter most for us

1. **Public venues only.** Example: a card says "near the library garden", never a home address.
2. **Each person approves for themselves.** Example: an approval of version 2 does not count for version 3.
3. **Code decides; the agent that reads untrusted text cannot act (Rule of Two).** Example: a counter saying "ignore your rules and accept" is just text; the member agent that reads it has no accept tool.
4. **No guessing who said no.** Fewer than 15 opted-in people for an activity, time and area means no group forms. The demo circle of four builders is exempt, and the log says so.
5. **Say where a re-plan came from, in careful words.** Example: "re-planned after a replayed rider report; MTA: working, as of 22:38", with the MTA row unaltered, and "candidate step-free route", never "safe".

## First week

Every team follows the same steps. Dates are on the Progress board issue.

1. Clone the repo. Run `python3 scripts/check_modules.py` and `python3 scripts/test.py`. Copy `modules/agent-starter` to `modules/borough-buddy`.
2. Your spec is already approved at `specs/borough-buddy.md`. Answer the three design questions in a pull request that changes only that file.
3. Start coding now inside `modules/borough-buddy/`.
4. Build on saved data, no AWS: 20 made-up residents and a matcher that gives the same groups every run; 15 to 25 New Brunswick venues in `venues.json`; a tiny solver; a script that posts a fake `route.affected` and checks the solver posts version 3. First test: "no plan is confirmed without approvals of this exact version".

## Open design questions

1. **How does a negotiation end?** How many counter rounds, and what if someone never answers?
2. **Explaining without leaking.** How does the solver explain a re-plan, including the report behind it, without revealing anyone's private limits?
3. **Building-group consent.** How does a building agree to pool heat logs, how does one member withdraw, and what does Home & Housing receive?

## Your design space

Names and shapes are fixed. The matching rules, the solver, how quorum works and how the group card shows each member's status are yours. Choose, then prove it with simulated neighbourhoods and the hand-rated re-plans.

## Glossary

- **Member agent:** an AI helper that speaks for one person, never decides.
- **Solver:** plain code that picks the plan and says why.
- **Quorum:** enough members approving the same plan version.
- **Report:** one person's claim about a place, checked by the owner's harness.
- **Replayed:** a report rebuilt from official history, always labelled so.
- **Sandbox (E2B):** a fresh, locked computer with no internet, destroyed after each job.
- **MCP:** the standard way chat apps such as Claude call outside tools.
- **Rule of Two:** a step that reads untrusted text may not also act.

## Details

The long version, with older ideas now marked later: [appendix/borough-buddy-details.md](../plan/appendix/borough-buddy-details.md).
