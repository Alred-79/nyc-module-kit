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

Each group has **one branch**: `group-1`, `group-2`, `group-3` or `group-4`. Everything reaches `main` through a pull request that a maintainer approves.

1. Accept your GitHub invitation and read [RULES.md](RULES.md).
2. Switch to your group branch:
   ```bash
   git clone https://github.com/Alred-79/nyc-module-kit.git
   cd nyc-module-kit
   git checkout group-1   # your number
   ```
3. **Send your spec first.** Follow [specs/README.md](specs/README.md). No code is accepted until it is merged.
4. Copy a starter into your folder, named as in your spec:
   ```bash
   cp -r modules/agent-starter modules/your-module-name   # or modules/_template for non-agent work
   ```
5. Fill in `manifest.json`, write your code and tests in that folder, then check it:
   ```bash
   python3 scripts/check_modules.py
   python3 scripts/test.py
   ```
6. Push your branch and open a pull request into `main`.

Progress for all groups is on the **Progress board** issue. Branch rules are in [CONTRIBUTING.md](CONTRIBUTING.md).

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
| [`specs/`](specs/README.md) | One approved spec per group. |
| `modules/` | One folder per group. `_template` is the starter, `tree-card` the worked example. |
| `foundation/` | Small shared code: dated snapshots, address to place ID, stamped facts, manifest check. |
| `guide/` and `docs/` | The visual guide: ideas, template projects, planner, scorecard, glossary. Open `docs/index.html` in a browser. |
| [`data-sources/`](data-sources/README.md) | Free data and APIs: a hand-picked list with live checks, the full city and state catalogs, and what to avoid. |
| [`examples/`](examples/README.md) | Niche project ideas that other people have built, to spark your own. |
| `scripts/`, `tests/` | Checks run on every pull request. |

The foundation is a starting version. Change it through a pull request that other groups can discuss.

## License

MIT for this repository. See [CONTRIBUTING.md](CONTRIBUTING.md) before reusing code from another project.
