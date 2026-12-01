# NYC Module Kit

**Build anything that helps someone in New York get something done about a place.**

Each group builds its own module. Shared place IDs, dated data and one connection format let the modules add up to one open-source project.

## Is your idea in?

It must pass all three:

1. **A person.** You can name who it is for and what they finish with it.
2. **A place.** Its information ties to an address, building, street or station using shared IDs.
3. **A hand-off.** It is useful alone, and offers at least one thing another module can use.

## The stack

Every agent module uses these. Details and setup are in [STACK.md](STACK.md).

| Part | Use |
|---|---|
| LangChain Deep Agents | The agent framework |
| Gemini | The model |
| E2B sandboxes | The only place model-written code runs |
| AWS | Hosting and storage |

Start from [`modules/agent-starter`](modules/agent-starter/README.md).

## Start working

The shared code and checks need Python 3.10 or newer and no packages. Agent modules need Python 3.11 or newer and their own requirements.

1. Read [RULES.md](RULES.md).
2. Open a **Claim a module** issue so two groups don't build the same thing.
3. Copy the starter folder and make a branch:
   ```bash
   git checkout -b module/your-module-name
   cp -r modules/agent-starter modules/your-module-name   # or modules/_template for non-agent work
   ```
4. Fill in `manifest.json`, then write your code and tests in that folder.
5. Check it, then open a pull request:
   ```bash
   python3 scripts/check_modules.py
   python3 scripts/test.py
   ```

See a working module first:

```bash
python3 modules/tree-card/card.py "108-05 70 Avenue, Queens"
```

## Certificate errors

Some Python installs lack a root certificate that city sites use, so a download fails with a certificate error. Certificate checking stays on; point Python at a certificate list that includes it. On macOS:

```bash
security find-certificate -a -p /System/Library/Keychains/SystemRootCertificates.keychain > ~/macos-roots.pem
export SSL_CERT_FILE=~/macos-roots.pem
```

## What's here

| Folder | What it holds |
|---|---|
| `modules/` | One folder per group. `_template` is the starter, `tree-card` the worked example. |
| `foundation/` | Small shared code: dated snapshots, address to place ID, stamped facts, manifest check. |
| `guide/` and `docs/` | The visual guide: ideas, template projects, planner, scorecard, glossary. Open `docs/index.html` in a browser. |
| [`data-sources/`](data-sources/README.md) | Free data and APIs: a hand-picked list with live checks, the full city and state catalogs, and what to avoid. |
| [`examples/`](examples/README.md) | Niche project ideas that other people have built, to spark your own. |
| `scripts/`, `tests/` | Checks run on every pull request. |

The foundation is a starting version. Change it through a pull request that other groups can discuss.

## License

MIT for this repository. See [CONTRIBUTING.md](CONTRIBUTING.md) before reusing code from another project.
