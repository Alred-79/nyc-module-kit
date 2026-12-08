# Verify planner inference

Every new report stores its explanation and a `planner` object. Every follow-up returns its own `{answer, planner}`. Older saved reports can have no planner metadata. Keep their provenance unknown.

| `planner.source` | What generated the explanation |
| --- | --- |
| `bedrock` | The LangChain Deep Agent selected existing evidence statements. The server validated those IDs and found an HTTP 200 and AWS request ID on the coordinator's final `Reading` tool call. The reply includes the requested `model_id`, the request endpoint's `region`, and that call's `request_id`. |
| `fixture` | The deterministic replay selected evidence from its synthetic report. |
| `fallback` | Live inference or validation failed. The app used its deterministic evidence reader and retained the report's original facts. On the initial job this returns partial status. |

Both a live provider failure and a model failure can produce a partial job. A partial report can still carry a verified Bedrock explanation. Read `planner.source` for each individual answer. The AWS request identifier is a correlation field supplied by the SDK. Keep the app's structured facts and the provider section alongside each explanation.

## Test with an Ohio profile

One option for the current graph is **US Amazon Nova 2 Lite**, inference profile `us.amazon.nova-2-lite-v1:0`. AWS lists Ohio as a US source region and Ohio, Northern Virginia and Oregon as possible destinations. The request region in the app always describes the client endpoint. Nova supports Converse tools, and LangChain's nonstreaming Converse adapter exposes the AWS response metadata. [Nova 2 Lite regional availability](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-2-lite.html) · [Amazon Nova 2 tool calling](https://docs.aws.amazon.com/nova/latest/nova2-userguide/using-tools.html) · [LangChain Bedrock integration](https://docs.langchain.com/oss/python/integrations/chat/bedrock)

For an AWS CLI browser-login profile, install the CRT extra in the local development environment with `uv pip install --python .venv/bin/python "boto3[crt]==1.44.20"`. ECS uses its task role. From the workspace root, run the following under a profile authorized for inference. This makes billable model calls using only the bundled synthetic Midtown evidence. It does not require ECS, real inspection documents, or a running application server.

```sh
AWS_PROFILE=blueprint AWS_REGION=us-east-2 BEDROCK_MODEL_ID=us.amazon.nova-2-lite-v1:0 \
  .venv/bin/python -m backend.probe_bedrock
```

A successful probe exits zero and prints a grounded answer, its model ID, region and AWS request ID. Missing credentials, unavailable model access, throttling, invalid tool output and network failures result in a nonzero exit. A workstation run exercises that profile. To check the ECS task role, plan a shift through the deployed API or app, verify `report.planner`, then ask a follow-up and inspect `planner` on the new answer. For the US profile, allow `bedrock:InvokeModel` for the applicable inference profile and its destination foundation models. Organization policies must also permit the relevant destination regions. [Bedrock cross-region permissions](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-prereq.html)

Inspection and opportunity facts always come from the report. The graph can use a location, market or compliance specialist to select an explanation, including component trade-offs, missing evidence, a documented restriction or corrective steps. Each operator question starts a fresh graph scoped to its report. Long-term conversation history is outside this pilot.

## Compare two saved shifts

Foodies computes per-location health and gross sales scenarios in Python. Ask the location specialist about health or the market specialist about dollars per minute. Each sales statement carries the ticket, capture and capacity assumptions used for that report. The comparison tool can retrieve the highest modeled rate in each shift with citations to both snapshots. A missing source or a vending restriction can leave a location without a sales estimate.

An operator can compare two distinct recommendation snapshots from the same evidence mode. The service authorizes both reports before passing them to `compare_shifts`. The comparison reads each saved shift's original evidence. Refreshing either report creates a separate snapshot.

This workflow uses a LangChain agent with one task-specific tool, `compare_shift_evidence`. It can read the two reports' precomputed overview, restrictions, competition, weather and traffic findings. It receives no database handle, network tool, filesystem or other tenant records. The model has three calls to choose up to five findings. Each selected finding must have been returned by that run's comparison tool, and the selection must include a finding about both shifts. The server renders the stored text and attaches citations keyed by both report ID and evidence ID. The same final-call Bedrock request metadata is required as for a single-report explanation. A fixture or fallback response runs the identical evidence comparisons.

The comparison shows how many sites qualified in each report, which sites were blocked, where a dated truck observation covered the entire service window, and the available precipitation forecast and fixed-establishment listing at each report's first unblocked site. Opening hours and actual curb availability remain field checks. Opportunity scores are relative to the candidates in each original shift. A station comparison needs a shared site and station, the same source and transformation version, equal service-window lengths, and complete whole-hour samples on matching historical dates for the appropriate local weekday and daypart. A gap appears when the windows or evidence are incompatible.
