# Focus

Decided 2026-12-04. Where a spec or appendix lists more, this file and each spec's "What makes this more than a chatbot" and scope sections win.

> **Update 2026-12-05: the thesis changed.** The product is now the open NYC "check a claim" layer in THESIS.md, and THESIS.md wins wherever this file disagrees. In short:
> - Every headline must pass the four-part standard in THESIS.md (checked against the city, shared and correctable, sourced and timed, leads to an action). "It runs overnight" is a feature, not a moat. The moat is the verified record, the replay set, published scores and tested joins.
> - Headlines: the owner's "check a claim" API; an elevator report that contradicts the MTA moves `latest_departure` and the group re-approves (enRoute and Borough Buddy); a pooled heat case on a 3D building card checked against HPD (Home & Housing); a summons photo checked against OATH, then the ledger (Deadlines); optional street flood vs FloodNet (owner).
> - The owner now owns the reports database, the verify harness and the 3D card shell. `intake` stays enRoute's and is shared.
> - Cut as headlines: bike racks, the shovel crew, the shade walk, the rain plan, the 3D lease card, AR-lite and the vendor spot table parts that look like enforcement tracking.
> - The 2026-12-04 table below is kept for history; the team specs are being updated to match.

## The problem

The plan read like an everything app. Seven scenarios didn't connect, and many features (read my pay screenshot, school dates to a calendar, lottery alerts) are things anyone can do with Claude and a few MCP servers. A feature now earns a place only if it needs one of these:

- **(a) Memory** a personal assistant doesn't have: city changes recorded over weeks, baselines, slip history.
- **(b) Acting overnight, unasked, for many people,** with tested deadline and rule logic.
- **(c) Several people's agents reaching one plan,** and re-planning together when the city changes.
- **(d) Bounded autonomy** with receipts and Undo, across people and time.
- **(e) Judgements on precomputed joins** (elevator to entrance to route; building to violations to hearings).

One-shot "upload X, get Y" features move to later ideas.

## Decisions

| Team | Focus | Signature | Why a chatbot with MCP tools can't |
|---|---|---|---|
| 1 · enRoute | Ask, See and Discover on the way, plus night routing that gets everyone home: saved trips re-checked overnight against planned work, and a `latest_departure` other teams use. | Get everyone home (c, b, d); overnight Trip Watch (b, d); elevator slip memory as one ingredient (a) | Planned work ships as a schedule file, not an answer. Each member's last safe trip home, re-checked overnight for a group, needs routing built and tested ahead. |
| 2 · Borough Buddy | Groups where each person's agent speaks for them: nights out where everyone gets home, cross-building tenant groups and weather check-ins. | Group re-plan with quorum (c, d); check on your neighbours (b, c); the solver as `solve_group` | Your Claude can't see five other people's limits or last trains, hold one plan version each must approve, or start a check-in when a warning lands. |
| 3 · Deadlines | Overnight hearing alerts for every watched property, a vendor fleet for anyone who vends or wants to, and the ledger every team acts through. | Overnight fan-out with tested rules (b); vendor fleet (c, b, d); standing permissions (d) | Nobody asks about a summons they don't know exists, one vendor's chat can't see eleven other carts, and legal spots need cited, tested rules. |
| 4 · Home & Housing | City memory for your home: a lease record before you sign, your owner's other buildings, and weeks of heat evidence, pooled if neighbours agree. | Lease record (a, e); owner portfolio (e, c); pooled heat case file (a, c) | Building IDs joined across agencies, peer baselines and grouping about 200,000 registrations are built and tested ahead; live feeds drop the history. |

**Must ship (5 each)**

- **enRoute:** Ask/See/Discover; Trip Watch for late-night and step-free trips (overnight, T-60, T-15) against planned work, outages, closures and events; night routing with `plan_route` on the MTA supplemented timetable plus `latest_departure`; planned-work record and slip ledger with an E2B backtest; `route_affected` plus saved test data.
- **Borough Buddy:** the core app; member agents plus a plain-code solver with quorum on the version hash; the solver also exposed as `solve_group`; city re-plans including night-out mode on `latest_departure`; building groups as the consent channel for pooled heat logs, cross-building owner groups and weather check-ins; the meetup MCP App card and E2B simulated neighbourhoods.
- **Deadlines:** Never Default with the 75-day card and lead-time backtest; the approval ledger; standing permissions and kill switch; playbooks with tests (hearing dates and the cited vendor spot table), PDF packets and `deadline.due`; the vendor fleet through `solve_group`, re-planned overnight.
- **Home & Housing:** recorder plus an E2B two-year backfill (HPD, DOB permits, after-hours variances, 311 noise) and a PLUTO peer baseline; matcher plus daily brief with fact checker; lease record (`building_record`); owner portfolio (`owner_portfolio`, company names and counts only); heat case file with pooled counts.

**Later ideas**

- **enRoute:** Snap-a-Notice, e-bike routes. (Station and Building X-ray became layers on the owner's 3D card shell on 2026-12-05; the station layer is must-ship for the elevator headline.)
- **Borough Buddy:** open-spot fill, Protect My Block, new-arrival buddy.
- **Deadlines:** parking tickets, pay check, licence and TLC lists, school dates, testimony packet.
- **Home & Housing:** apartment video, lottery alerts, first-month checklist.

**Hard calls**

- **Apartment video moves to later.** The privacy work is good, but at its core it is "upload a video, get a list", which a chatbot with vision mostly does. Weeks of pooled heat evidence is what only we can do.
- **Building X-ray as a stand-alone feature moves to later.** One building lookup is one question to an open-data MCP server. Since 2026-12-05, 3D building and station cards are the owner's card shell with team layers, must-ship only where a headline needs them (enRoute's station layer, Home & Housing's heat-by-floor layer).
- **Headlines changed on 2026-12-05.** Elevator data is now one ingredient of "get everyone home", not a headline. The vendor idea came back as a must-ship fleet, and the lease record and owner portfolio replace "unusual for this building" as Home & Housing's headlines.
- **Four new functions, no ownership change.** `latest_departure` (enRoute), `solve_group` (Borough Buddy), `building_record` and `owner_portfolio` (Home & Housing) are added to the SHARED.md Connections table. Building groups reuse Borough Buddy's closed circles.
- **Owner portfolios never show people.** Links use only the company name and business address on HPD registrations, never a person's name and never a managing agent alone; an individual owner shows "owner is a person; portfolio not shown". We write our own grouping and never copy JustFix's GPL code.

## Stories across the city

Scope is everything New York (owner, 2026-12-05). Each team's demo story is a different New Yorker, and they meet only through shared events. The platform, the "Claude can't do this" standard and the standout use cases are in [PLATFORM.md](PLATFORM.md).

1. **Home & Housing.** Priya pastes a Crown Heights listing and gets a lease record before she signs. Ana rents near Fordham Road in the Bronx; her 11 pm log of 58°F is her third night failure this week, and the owner portfolio finds two more of her owner's buildings failing, whose tenants join through a building group, counts only.
2. **Deadlines.** Twelve carts are spread across Saturday's events overnight and re-planned when a fair is cancelled. Rosa owns a house in East Flatbush. The overnight run checks every watch, finds a summons and works out "Prepare by Jan 12" for the Jan 19 hearing from a cited rule; her standing permission adds the reminder, with Undo.
3. **enRoute.** Dana uses a wheelchair and lives in the Bronx. Weekend planned work changes her trip home, so `latest_departure` gives Borough Buddy her last step-free departure. Trip Watch also switches her weekday trip at T-60 under her no-stairs grant when her transfer elevator is out. It never promises a return time.
4. **Borough Buddy.** Six friends from three boroughs plan a Friday night out, Dana among them. Planned work moves her `latest_departure` earlier, the solver moves the venue, and all six re-approve version 3, one from the MCP App card in their own Claude. A cold-weather warning later starts a building group's check-in.

Every action goes through one ledger and lands in each person's brief. Borough Buddy runs live in the New Brunswick test region; the rest replays recorded NYC data.

## Facts to keep straight

- Heat season is Oct 1 to May 31. From 6 am to 10 pm the minimum is 68°F, only when it is below 55°F outside. From 10 pm to 6 am it is 62°F regardless.
- Planned MTA elevator outages start overnight (10 pm to 4 am); daytime outages in the story are unplanned. Never show a return estimate as a promise.
- Planned subway work comes from the MTA supplemented timetable (next 7 days, refreshed daily). The MTA's live alert and elevator feeds returned 403 from our test machine on 2026-12-05; check access with an API key before relying on them.
- No open dataset lists streets where vending is barred, and no DOHMH vendor permit dataset is current; the fleet's spot table is hand-built for one pilot area.
- FloodNet events arrive in a monthly batch (latest 2026-11-22), so they rank streets; the live trigger is a weather service warning.
- Missed-hearing window: 75 days, once per summons (48 RCNY 6-21(e)).
- Re-check any ratio of OATH defaults to decided cases before a slide (INTEGRATION §7).
- The story's pooled and slip counts are demo fixtures, not results.
