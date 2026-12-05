# The Plan

This folder is the starting plan for the NYC agent: four teams, four modules, one proactive agent that watches NYC open data for people, coordinates them and acts only with their approval. Sponsors: LangChain Deep Agents, E2B and AWS (including Bedrock).

Every team's spec is already approved and on main at `specs/<branch>.md`, copied from the team files here. The bot reviews code against it.

## What is here

| File | What it is |
|---|---|
| [SHARED.md](SHARED.md) | The contracts every team builds on: shapes, events, cross-module tools, rules, the one-service architecture, AWS accounts and cost caps |
| [enroute.md](enroute.md) | enRoute (`enroute-waypoint`): place graph, routes, intake, Building and Station X-ray, Trip Watch |
| [borough-buddy.md](borough-buddy.md) | Borough Buddy (`borough-buddy`): coordination service, live negotiation, MCP server, web shell |
| [food-carts.md](food-carts.md) | Deadlines & Licences (`deadlines`): playbooks, approval ledger, PDF packets, pay check |
| [first-arrival.md](first-arrival.md) | Home & Housing (`home-housing`): recorder, matcher, daily brief, heat case file, building watch |
| [INTEGRATION.md](INTEGRATION.md) | How the modules meet: demo script, who calls whom, combined cost, evaluation hours, decisions already made |

## How to read it

1. **SHARED.md first.** Learn what is **FIXED** (the seams between teams) and what is yours.
2. **Your team file next.** It explains why the module exists, the data it uses and the pitfalls already found, then gives a suggested approach and a "Your design space" section of open problems.
3. **INTEGRATION.md last.** It shows what your module must do with the others on demo day.

Anything in a team file that is not in SHARED.md's FIXED list is a suggestion. Function names, internal tables, sub-agent breakdowns and screen layouts are yours to change.

## Changing your spec

1. Your approved spec is `specs/<branch>.md` (for example `specs/enroute.md`). It matches your team file in this folder.
2. Keep every FIXED part as it is: the shapes, events and tool signatures you own or call, the rules, consent and approval. If you need a change, propose it in a "Proposed contract changes" section; additive changes are easy, breaking ones need all four teams (SHARED rule 10).
3. Answer the three open design questions, and replace the suggested approach with your own design where you disagree, saying why.
4. Open a pull request that changes only `specs/<branch>.md`. Merged means approved. Your code changes only `modules/<your-module>/`.

## Order of work

| Step | What happens | Done when |
|---|---|---|
| 1. Contracts | Spec PRs merged; the owner pushes `foundation/schemas.py` and `foundation/bus.py`; the recorder is running | Contract freeze: from here, changes are additive only |
| 2. Build against stubs | Each team builds locally with no AWS, using fixtures, the replay harness and stubs of the other modules' tools | Your flows pass offline in CI |
| 3. Integrate | The shared dev box goes up; every module deploys from `main`; cross-team flows run end to end | Every demo flow passes on dev |
| 4. Live day | About 24 hours on live city feeds; incidents written up and fixed | Latency, cost and failure numbers logged |
| 5. Demo | Runs on replayed history, with live-day numbers at the end | |

## Ground rules (from the repo README)

- Use at least two sponsor tools.
- Ask first before touching personal data or taking any action; nothing is submitted or paid for on anyone's behalf.
- Allowed data only: see `data-sources/SOURCES.md` and `data-sources/AVOID.md`.
- Never commit keys or personal data.
