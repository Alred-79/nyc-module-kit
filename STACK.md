# Setup notes

| Tool | Package | Key |
|---|---|---|
| LangChain Deep Agents | `deepagents` | |
| Gemini (optional; the starter's model) | `langchain-google-genai` | `GOOGLE_API_KEY` |
| E2B | `e2b-code-interpreter` | `E2B_API_KEY` |
| AWS | `boto3` | Your AWS credentials |

There is no shared AWS account or deployment script here. Each group picks its own services.

A working example of Deep Agents, Gemini and E2B is in [modules/agent-starter](modules/agent-starter/README.md).

## Good habits

- Run model-written code in an E2B sandbox, with your keys left out and internet off unless needed.
- Set a recursion limit on agent runs and a spending alert on your accounts.

## Certificate errors

Some Python installs lack a root certificate that city sites use, so a download fails. Keep certificate checking on and point Python at a list that includes it. On macOS:

```bash
security find-certificate -a -p /System/Library/Keychains/SystemRootCertificates.keychain > ~/macos-roots.pem
export SSL_CERT_FILE=~/macos-roots.pem
```
