import { ChatBedrockConverse } from '@langchain/aws';
import type { BaseChatModel } from '@langchain/core/language_models/chat_models';
import { ChatOpenAI } from '@langchain/openai';

const OPENROUTER_BASE_URL = 'https://openrouter.ai/api/v1';
const DEFAULT_OPENROUTER_MODEL = 'nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free';
const DEFAULT_BEDROCK_REGION = 'us-east-2';

/** Every Bedrock call is labelled with our module so the owner can see our cost. */
export const BEDROCK_REQUEST_METADATA = { module: 'borough-buddy' } as const;

class TaggedChatBedrockConverse extends ChatBedrockConverse {
  override invocationParams(options?: this['ParsedCallOptions']) {
    return {
      ...super.invocationParams(options),
      requestMetadata: { ...options?.requestMetadata, ...BEDROCK_REQUEST_METADATA },
    };
  }
}

/** True when AWS Bedrock is configured: a model id plus a Bedrock API key or AWS credentials. */
export function bedrockConfigured(env: NodeJS.ProcessEnv = process.env): boolean {
  return Boolean(
    env.BOROUGH_BUDDY_BEDROCK_MODEL &&
      (env.AWS_BEARER_TOKEN_BEDROCK || (env.AWS_ACCESS_KEY_ID && env.AWS_SECRET_ACCESS_KEY) || env.AWS_PROFILE),
  );
}

/** True when any planner model (Bedrock or OpenRouter) is configured. */
export function plannerModelConfigured(env: NodeJS.ProcessEnv = process.env): boolean {
  return bedrockConfigured(env) || Boolean(env.OPENROUTER_API_KEY);
}

/**
 * AWS Bedrock (our sponsor tool) is used when BOROUGH_BUDDY_BEDROCK_MODEL and AWS
 * credentials are set. Otherwise OpenRouter, whose OpenAI-compatible API ChatOpenAI can
 * call by changing the base URL. Set OPENROUTER_MODEL to any tool-calling model slug.
 */
export function createPlannerModel(env: NodeJS.ProcessEnv = process.env): BaseChatModel {
  if (bedrockConfigured(env)) {
    return new TaggedChatBedrockConverse({
      model: env.BOROUGH_BUDDY_BEDROCK_MODEL!,
      region: env.AWS_REGION ?? DEFAULT_BEDROCK_REGION,
      ...(env.AWS_BEARER_TOKEN_BEDROCK ? { bedrockBearerToken: env.AWS_BEARER_TOKEN_BEDROCK } : {}),
      temperature: 0.3,
      maxRetries: 1,
    });
  }

  const apiKey = env.OPENROUTER_API_KEY;
  if (!apiKey) throw new Error('No planner model: set BOROUGH_BUDDY_BEDROCK_MODEL with AWS credentials, or OPENROUTER_API_KEY');

  return new ChatOpenAI({
    model: env.OPENROUTER_MODEL ?? DEFAULT_OPENROUTER_MODEL,
    apiKey,
    temperature: 0.3,
    configuration: { baseURL: OPENROUTER_BASE_URL },
  });
}
