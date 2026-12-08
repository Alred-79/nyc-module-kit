import { eligiblePlanningInterests, planEvent } from "@boroughbuddy/agent";
import type { ResidentContext } from "@boroughbuddy/shared";
import { z } from "zod";

const responseSchema = z.object({
  stopReason: z.literal("end_turn"),
  output: z.object({
    message: z.object({
      content: z.tuple([z.strictObject({ text: z.string().max(100) })]),
    }),
  }),
});

export async function planWithActivityRanking(
  context: ResidentContext,
  now: Date,
) {
  const options = eligiblePlanningInterests(context).flatMap((interest) => {
    const result = planEvent(context, now, interest);
    const proposal = result.proposal;
    if (!proposal) return [];
    return [
      {
        result,
        category: proposal.category,
        interest,
        supporterCount: proposal.expectedAttendance,
        recentCategoryCount:
          context.recentCategoryCounts.get(proposal.category) ?? 0,
      },
    ];
  });
  const baseline = options[0]?.result ?? planEvent(context, now);
  if (process.env.BOROUGH_BUDDY_MODEL_ENABLED !== "true") {
    return { result: baseline, ranking: "disabled" };
  }
  if (options.length === 0)
    return { result: baseline, ranking: "no_candidate" };
  const region = process.env.AWS_REGION ?? "us-east-2";
  const model =
    process.env.BOROUGH_BUDDY_BEDROCK_MODEL ?? "us.amazon.nova-lite-v1:0";
  const key = process.env.AWS_BEARER_TOKEN_BEDROCK;
  if (!key || !/^[a-z]{2}-[a-z]+-\d$/.test(region)) {
    return { result: baseline, ranking: "unconfigured" };
  }
  try {
    // Only built-in taxonomy values and thresholded aggregate counts leave the worker.
    const choices = options.map(
      ({ category, interest, supporterCount, recentCategoryCount }, index) => ({
        choice: index + 1,
        category,
        interest,
        supporterCount,
        recentCategoryCount,
      }),
    );
    const response = await fetch(
      `https://bedrock-runtime.${region}.amazonaws.com/model/${encodeURIComponent(model)}/converse`,
      {
        method: "POST",
        redirect: "error",
        headers: {
          Authorization: `Bearer ${key}`,
          "Content-Type": "application/json",
        },
        signal: AbortSignal.timeout(4000),
        body: JSON.stringify({
          system: [
            {
              text: "Choose one eligible free activity for a small neighbor meetup. Favor activities that are easy for strangers to join, have broad support, and add variety. Reply with only its choice number.",
            },
          ],
          messages: [
            { role: "user", content: [{ text: JSON.stringify(choices) }] },
          ],
          inferenceConfig: { maxTokens: 12, temperature: 0 },
        }),
      },
    );
    if (!response.ok) return { result: baseline, ranking: "provider_error" };
    const parsed = responseSchema.safeParse(await response.json());
    const answer = parsed.data?.output.message.content[0].text.trim() ?? "";
    const selected = /^[1-9]\d*$/.test(answer)
      ? options[Number(answer) - 1]
      : undefined;
    return selected
      ? { result: selected.result, ranking: "bedrock_selected" }
      : { result: baseline, ranking: "invalid_response" };
  } catch {
    return { result: baseline, ranking: "provider_error" };
  }
}
