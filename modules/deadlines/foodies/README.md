# Foodies

Foodies is a desktop web app for NYC food-truck operators, built with React Native and Expo. Discover and compare up to three areas for a shift, inspect location health and modeled gross sales per minute, then open the source records or ask the planner about the trade-offs. The inspection helper turns a confirmed mobile-vending finding into a sourced checklist.

## Try the desktop demo

Python 3.12 and a supported Node.js runtime (22.13+, 24.3+ or 26+) are required. From this directory, start the API in one terminal.

```sh
python3.12 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal start Expo.

```sh
cd mobile
npm ci
npx expo start --localhost --port 8081
```

Open [the web app](http://localhost:8081) or [the API explorer](http://127.0.0.1:8000/docs). The fixture workspace creates an isolated local demo session. It uses the same FastAPI job API and SQLite worker as subsequent fixture requests, plus a bundled street atlas. It needs no cloud account or API keys.

- **Compare locations.** The opening example is a synthetic vegetarian-bowl truck, $10–15, with an operator-reported all-borough permit area. Start with December 8, 2026, noon–2 p.m. New York time. Select a map pin or a list row, then choose **Inspect selected area**.
- **Compare shifts.** From the lunch report, choose **Compare shifts** and select 5–7 p.m. on the same day, or pick a saved shift. Try “How did the rain forecast and nearby truck counts change?” The answer links each finding to its dated evidence. The local replay includes both lunch and dinner.
- **Compare another borough.** Choose **Edit shift**. The catalog covers Midtown, Downtown Brooklyn, Long Island City, Mott Haven and St. George. Each neighborhood has three candidate sites. Narrowing the radius may return fewer.
- **Ask a follow-up.** Ask about observed trucks, listed restaurants, transit, weather or restrictions. The demo looks up recorded facts. The AWS path uses a LangChain Deep Agent backed by Bedrock.
- **Work through an inspection.** Open **Inspection helper** and enter code **5D**, or choose the synthetic notice. Confirm the finding, answer questions about the handwashing facility, and mark individual tasks complete. The pilot also covers 6D and 6F. Unsupported codes receive an official-source handoff. A completed task records the operator's action.
- **Reopen a saved result.** Choose **Save report** and then **Saved reports**. Reopening preserves the original evidence dates. Refresh creates a new report. Offline access requires a previous save on that device.

## Run with live public feeds on this computer

Start this API in place of the fixture API, then open the same local Expo web app.

```sh
.venv/bin/python -m backend.local_web
```

Start with **Truck setup** to save your profile and plan a shift. In the shift editor, use a suggested center, a NYC address or coordinates and set a search radius. On each live scan, Foodies finds nearby station areas from the official MTA directory and checks the shift against published traffic, weather and vending evidence. The map and results use the new search center. Station pins identify areas to scout. Pick a curb on-site and check its signs, clearance and vending rules.

Use the planner's refresh action to run the current search again. Saved reports retain the area, truck profile and source timestamps from the original scan. Weather and transit conditions can update with a new scan. Ridership used for sales estimates comes from historical MTA records, and reported dollars per minute depend on editable scenario assumptions.

The API listens on `127.0.0.1:8000` and keeps private operator sessions and reports in `.data/foodies-public.sqlite3`. It needs no cloud credentials. Explanations and shift comparisons use the deterministic planner by default. To opt into billed Bedrock calls with an authorized named profile, set `SCOUT_LOCAL_BEDROCK_PROFILE` and `BEDROCK_MODEL_ID` before starting the API. Local inspection entry accepts manually confirmed findings. The hosted deployment provides image extraction.

## Present the AWS web app

Open the deployed HTTPS site in a desktop browser. Sign in with the pilot account and open a saved Midtown service window. Select a location on the map to inspect its inputs, or choose **Compare shifts** to compare the lunch and dinner reports. The private pilot login lives on the deploying workstation. The hosted site uses Cognito, live evidence and Bedrock.

The sales scenario starts with a $12 ticket, 0.5% assumed capture and capacity for 30 orders per hour. Operators can change those inputs. The result represents modeled gross sales before costs. Public traffic records and weather feeds provide context. The truck's own sales ledger is the source for realized revenue.

## Implementation

| Component | Responsibility |
|---|---|
| `mobile/` | Expo Router and TypeScript interface, TanStack Query, foreground location on request, map/list, operator intake, saved reports and inspection checklist |
| `backend/domain.py` | Restriction and permit checks, nullable scores, coverage thresholds, official compliance retrieval |
| `backend/adapters.py` | Bounded MTA, DOT, DOHMH and NWS requests with freshness, timeout and incomplete-result handling |
| `backend/agent.py` | LangChain Deep Agents coordinator, location/market/compliance specialists, bounded evidence tools, job-local filesystem and model-call budget |
| `backend/main.py`, `worker.py`, `store.py` | Authenticated job, profile, observation, checklist and private upload APIs, renewable worker leases and structured stage recovery |
| `infra/scout.yml` | AWS deployment in us-east-2 with ECS Fargate, HTTPS load balancer, Cognito, DynamoDB, S3, optional Textract, Amazon Location and CloudWatch |

The score weights are traffic 45%, competition 30%, cuisine 15% and weather 10%. A ranked area needs traffic evidence and at least 70% coverage. A restricted area stays visible with its reason and no score. Incomplete permit or signage checks are labeled for review. Scores compare the selected cohort. MTA station entries are a historical proxy, cuisine listings describe supply, and mobile-vendor listings and recent truck observations are displayed separately.

The Deep Agent reads only the current report's evidence through its tools. It can delegate and choose sourced statements and follow-up questions. Backend code owns all facts, scores, rule checks and checklist mutations. If inference fails, the API preserves the structured report. SQLite and DynamoDB persist structured job stages so a restarted worker can resume.

See the [adapter notes](docs/adapters.md), [AWS deployment guide](docs/aws.md), [desktop web deployment](docs/phone.md), [LangChain and Bedrock verification](docs/bedrock.md) and [NYC Module Kit](https://github.com/Rutgers-Blueprint-Agentic-Engineering/nyc-module-kit). This is a standalone implementation of the supplied food-truck proposal. The upstream `food-carts` branch has a separately approved deadlines module.

## Checks

```sh
.venv/bin/python -m unittest discover -s backend/tests -v
cd mobile
npx tsc --noEmit
npx expo lint
npx expo export --platform web
```

The Android development build was installed on an API 35 emulator. A Queens shift comparison completed with MapLibre rendering the offline atlas. The iOS JavaScript bundle exported successfully. Building and launching the iOS binary requires Xcode.

The offline tests exercise borough and time exclusions, missing/deduplicated/stale evidence, DST, diagnostic confirmation, job retries, tenant isolation and real SDK specialist delegation with a local model double.

On the development Mac, 50 sequential fixture jobs per workflow over loopback HTTP took **21.1 ms p50 / 24.5 ms p95** for a Midtown shift and **18.7 ms p50 / 22.1 ms p95** for a confirmed 5D checklist. These measurements cover job creation through final report download with 10 ms polling after one warm-up. Mobile rendering, live feeds and Bedrock latency are outside that measurement.

## Map sources

The bundled vector atlas contains pilot-area extracts from NYC Open Data, in a local metric projection. Rebuild it using `python3 scripts/build_atlas.py`. Atlas geometry is for orientation. Consult current signs, the official restricted-streets map, and the conditions on the actual permit before choosing a curb.

[NYC street centerlines](https://data.cityofnewyork.us/d/inkn-q76z) · [Building footprints](https://data.cityofnewyork.us/d/5zhs-2jue) · [Open space](https://data.cityofnewyork.us/d/y6ja-fw4f)
