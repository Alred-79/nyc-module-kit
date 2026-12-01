# Sponsor stack

Every project uses all four.

| Tool | How to use it | Docs |
|---|---|---|
| LangChain Deep Agents (`deepagents`) | Build agents with `create_deep_agent`. | https://docs.langchain.com/oss/python/deepagents/overview |
| Gemini (`langchain-google-genai`) | The model for your agent. Key: `GOOGLE_API_KEY`. | https://ai.google.dev/gemini-api/docs |
| E2B (`e2b-code-interpreter`) | Model-written code runs only in a sandbox, never on your machine or server. Key: `E2B_API_KEY`. | https://e2b.dev/docs |
| AWS (`boto3`) | Hosting and storage. | https://docs.aws.amazon.com |

## Habits

- Never commit keys. Use environment variables locally and AWS Secrets Manager when deployed.
- Do not pass your keys into a sandbox.
- Turn sandbox internet access off unless the task needs it, and kill sandboxes when done.
- Set a recursion limit on agent runs and a spending alert on AWS and your model account.
- Which AWS services to use is each group's choice. There is no shared AWS account or deployment script in this repository.

A working example of the first three is in [modules/agent-starter](modules/agent-starter/README.md).
