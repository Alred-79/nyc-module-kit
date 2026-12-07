import { ChatOpenAI } from '@langchain/openai';

const OPENROUTER_BASE_URL = 'https://openrouter.ai/api/v1';
const DEFAULT_OPENROUTER_MODEL = 'nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free';

/**
 * OpenRouter exposes an OpenAI-compatible API, so ChatOpenAI can talk to it by changing
 * the base URL. Set OPENROUTER_MODEL to any tool-calling model slug on OpenRouter.
 */
export function createPlannerModel(): ChatOpenAI {
  const apiKey = process.env.OPENROUTER_API_KEY;
  if (!apiKey) throw new Error('OPENROUTER_API_KEY is not set');

  return new ChatOpenAI({
    model: process.env.OPENROUTER_MODEL ?? DEFAULT_OPENROUTER_MODEL,
    apiKey,
    temperature: 0.3,
    configuration: { baseURL: OPENROUTER_BASE_URL },
  });
}
