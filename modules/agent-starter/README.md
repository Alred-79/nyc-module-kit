# agent-starter

The required stack in one small agent. Copy it to start your own module.

- **Person:** a resident asking about street trees at their lot.
- **Place:** tax lot (BBL).
- **Hand-off:** `trees_at(bbl)` returns an answer or `UNKNOWN` with evidence.

## Run it

Needs Python 3.11 or newer, a Gemini API key and an E2B API key.

```bash
pip install -r modules/agent-starter/requirements.txt
export GOOGLE_API_KEY=your-key E2B_API_KEY=your-key
python3 modules/agent-starter/agent.py "How many red maples are at BBL 4022210001?"
```

Set `GEMINI_MODEL` to use a different model. Never commit keys.

## Limits

The tree data is a 2015 survey, and its terms have not been checked. This example does not deploy anything to AWS.
