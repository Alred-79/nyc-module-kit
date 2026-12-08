# Foodies desktop pitch

Open the CloudFront HTTPS address for the existing Foodies deployment in a desktop browser. The site signs in through Cognito and reads each operator’s saved reports from the application API. The presenter uses a private synthetic operator account.

## Prepare the presentation

With the backend and web bundle deployed, run the pitch preparation command on the Mac that stores the pilot login.

```sh
.venv/bin/python scripts/prepare_foodies_demo.py blueprint-scout-pilot --profile blueprint
```

The command prints the desktop URL and the path of the private sign-in file. Its location remains `~/.config/curbside-scout/<Cognito pool ID>/pilot.json`. Use its username and password in the browser. The command creates an account on its first run, suppresses invitation emails, and reuses that account on subsequent runs. Credentials stay outside the Expo bundle.

The pitch follows a vegetarian bowl truck with an operator-reported all-borough permit. Foodies saves two Midtown reports for tomorrow in New York, noon–2 p.m. and 5–7 p.m. The illustrative scenario uses a **$12 average ticket, 0.5% capture and a capacity of 30 orders per hour**. The ticket, capture and capacity inputs are assumptions supplied to the scenario. The traffic, listed restaurants and other available observations come from the dated live source adapters.

The preparation command displays each location’s health score, its conditional gross sales per minute, restrictions, or missing evidence. It checks that the saved shifts reopen with the original evidence timestamps. It then calls the authenticated comparison endpoint, checks that its citations resolve to both source reports, and verifies a Bedrock model and AWS request ID for each explanation. Repeating the command with the same pitch date reopens the same shift jobs. Use `--refresh` to request and save new reports.

## Present the workflow

1. **Open Saved reports.** Reopen the Midtown lunch report. Show the selected area, date, shift length and source dates.
2. **Inspect a candidate.** Point out its location health score and evidence coverage. Explain the service-capacity limit when displaying gross sales per minute. The scenario estimates gross revenue before costs. Show a restricted area and its cited reason if one overlaps the shift.
3. **Compare shifts.** Select the saved evening report. Ask how the traffic evidence and gross sales scenarios differ between lunch and dinner. Open the Shift A and Shift B source references. The Bedrock receipt identifies the model-backed answer.
4. **Change an input.** In Plan a shift, change an area or service window and generate another report. Reopen the two saved pitch reports for the original comparison.

## Deploy or update

Use the existing `blueprint` AWS profile in Ohio, Docker and AWS CLI v2. Install the locked client dependencies once. To publish the desktop app and prepare the presentation together, run the following from the workspace root.

```sh
(cd mobile && npm ci)
aws sts get-caller-identity --profile blueprint
.venv/bin/python scripts/deploy_foodies.py --profile blueprint
```

The deployment command checks Bedrock tool access, builds and publishes the container, deploys the API and distribution, publishes the Expo web bundle and prepares the pitch account. Its `--preflight` option stops after checking the AWS identity, a billed model tool call and the CloudFront origin-facing prefix list. The deployment keeps the existing `blueprint-scout-pilot` and `blueprint-scout-pilot-network` stacks and the pilot ownership tag. Fargate, the ALB, public IPv4, model inference, storage and data delivery can incur charges. [AWS deployment guide](aws.md)

Publish the updated desktop frontend independently when the stack already has a healthy API.

```sh
.venv/bin/python scripts/publish_foodies.py blueprint-scout-pilot --profile blueprint
```

The publisher reads the existing stack outputs `WebBucket`, `DistributionId`, `PhoneUrl` and `ClientId`. CloudFront serves the private S3 assets and routes `/v1/*` and `/health` to the API on the same host. Publication verifies the exact HTML release on the dashboard, saved, comparison and compliance routes, the JavaScript entry bundles, and a live API health response. The account, saved-data and model checks run in the separate pitch preparation command.
