import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import { ChatBedrockConverse } from '@langchain/aws';
import { ChatOpenAI } from '@langchain/openai';

import { createPlannerModel, plannerModelConfigured } from './model';

const bedrockEnv = {
  BOROUGH_BUDDY_BEDROCK_MODEL: 'us.amazon.nova-lite-v1:0',
  AWS_BEARER_TOKEN_BEDROCK: 'test-token',
  AWS_REGION: 'us-east-1',
} as NodeJS.ProcessEnv;

describe('createPlannerModel', () => {
  it('uses AWS Bedrock when it is configured, labelled with our module', () => {
    const model = createPlannerModel({ ...bedrockEnv, OPENROUTER_API_KEY: 'also-set' });
    assert.ok(model instanceof ChatBedrockConverse);
    const params = (model as ChatBedrockConverse).invocationParams({ requestMetadata: { feature: 'planner' } } as never);
    assert.deepEqual(params.requestMetadata, { feature: 'planner', module: 'borough-buddy' });
  });

  it('falls back to OpenRouter when only its key is set', () => {
    assert.ok(createPlannerModel({ OPENROUTER_API_KEY: 'k' } as NodeJS.ProcessEnv) instanceof ChatOpenAI);
  });

  it('refuses with no model configured', () => {
    assert.equal(plannerModelConfigured({} as NodeJS.ProcessEnv), false);
    assert.throws(() => createPlannerModel({} as NodeJS.ProcessEnv), /No planner model/);
  });
});
