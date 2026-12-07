# Credentials

Keys live only in `modules/enroute-waypoint/.env` (git-ignored) or your shell. Never commit them.

| Variable | Needed for | Notes |
|---|---|---|
| `AWS_REGION`, `BEDROCK_MODEL_ID` | Ask, See | A Bedrock model with tool use and images. Tested with Amazon Nova 2 Lite: `us.amazon.nova-2-lite-v1:0` in `us-east-2`. Newer Claude models need the inference-profile ID (`us.anthropic...`), and AWS may block them on some accounts. |
| AWS credentials | Ask, See | An AWS profile (`AWS_PROFILE`) or access keys, allowed to call `bedrock:InvokeModel`. |
| `BEDROCK_MAX_TOKENS` | optional | Default 4000. It includes the model's thinking, so small values cut answers off. |
| `BEDROCK_VISION_MODEL_ID` | optional | A different model for photos. |
| `BEDROCK_PROVIDER` | optional | Needed only when the model ID is an inference-profile ARN, for example the owner's `module=enroute-waypoint` profile: `amazon` or `anthropic`. Every call already carries `module: enroute-waypoint` in its request metadata. |
| `E2B_API_KEY` | elevator checks in a sandbox, intake photos | From the E2B dashboard (e2b.dev), under API keys, or the owner's team key. Without it the check runs on our server and photos sent to `/intake` are not read. `E2B_CHECK_TEMPLATE` and `E2B_PHOTO_TEMPLATE` pick the owner's templates once they exist. |
| `GOOGLE_MAPS_API_KEY` | real routes and places | Without it walking routes come from OpenStreetMap and places are simulated. See [navigation.md](navigation.md), also for `SOCRATA_APP_TOKEN` and `NAV_MODE`. |

Load `.env` and start the server, from `modules/enroute-waypoint`:

```bash
pip install -r requirements.txt
set -a; . ./.env; set +a
uvicorn backend.main:app --port 8000
```

Check Bedrock alone: `python3 -m backend.agent`. Without the Bedrock settings the server still plans
routes, answers `/discover` and handles elevators and subway trips; `/chat` and `/see` return 503.
