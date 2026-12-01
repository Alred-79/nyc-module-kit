# NYC Module Kit

**Open-source AI agent projects for New York City, built side by side in one repository.**

Each group designs and ships its own project. The repository supplies a common agent stack, optional data tools, and protected branches so that every change to `main` is reviewed.

[How to use it](#how-to-use-this-repository) · [Rules](#rules) · [Protection and automation](#protection-and-automation) · [What is inside](#what-is-inside)

## Sponsor stack

Every project uses all four. Setup and good habits are in [STACK.md](STACK.md).

| Tool | Role in your project |
|---|---|
| [LangChain Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) | The agent framework |
| [Google Gemini](https://ai.google.dev/gemini-api/docs) | The model |
| [E2B](https://e2b.dev/docs) | The sandbox for any code the model writes |
| [AWS](https://docs.aws.amazon.com) | Hosting and storage |

[`modules/agent-starter`](modules/agent-starter/README.md) is a starter agent built on Deep Agents, Gemini and E2B. It does not deploy to AWS, and it has not been tested with live API keys.

## Rules

What you build is up to you. A few basics apply to everyone:

1. **Use the sponsor stack.** All four tools, each with a clear job.
2. **Respect people.** Ask before collecting personal data, collect only what you need, and let people delete it.
3. **Keep people in control.** A person confirms before an agent spends money, sends a message or shares their information.
4. **Be honest.** Say what you do not know. Never present a guess as a fact.
5. **Use data fairly.** Follow each source's terms and never get around an access block.
6. **Keep the repository clean.** No keys, personal information or downloaded datasets.

The full text is in [RULES.md](RULES.md).

## How to use this repository

Each group has **one branch**: `group-1`, `group-2`, `group-3` or `group-4`.

**1. Join.** Accept your GitHub invitation, then clone and switch to your branch:

```bash
git clone https://github.com/Alred-79/nyc-module-kit.git
cd nyc-module-kit
git checkout group-1   # your number
```

**2. Get your spec approved.** Copy [`specs/TEMPLATE.md`](specs/TEMPLATE.md) to `specs/group-N.md`, fill it in, push, and open a pull request into `main` that changes only that file. Merged means approved. Details are in [specs/README.md](specs/README.md).

```bash
cp specs/TEMPLATE.md specs/group-1.md
git add specs/group-1.md
git commit -m "Add group 1 spec"
git push
```

**3. Build.** After your spec is merged, bring `main` into your branch and create your folder, named exactly as the `Module:` line in your spec:

```bash
git fetch origin
git merge origin/main
cp -r modules/agent-starter modules/your-module-name
```

Update `manifest.json`, `README.md` and the tests in that folder. Your code pull requests may change only that folder.

**4. Check your work.**

```bash
python3 scripts/check_modules.py
python3 scripts/test.py
```

The checks on GitHub install no packages and hold no API keys. Write tests that run without either; the starter does this by importing sponsor libraries only when the agent runs.

**5. Open a pull request** from your branch into `main`. Once the checks pass and a maintainer approves, it is merged.

Need a change outside your folder, such as in `foundation/`? Open an issue and a maintainer will make it.

## Protection and automation

### Branch rules

| Rule | `main` | Group branches |
|---|---|---|
| Direct pushes | Blocked | Allowed |
| Force pushes and deletion | Blocked | Blocked |
| Pull request and maintainer approval | Required | |
| `check` and `guard` pass, branch up to date | Required | |
| Fresh approval after new commits | Required | |
| Review comments resolved | Required | |

Collaborators cannot create other branches. Repository admins can override the `main` rules when merging a pull request, but cannot push to `main` directly.

### The repository bot

The bot runs on GitHub Actions: on every pull request, on every change to `main`, and on a schedule of about every 30 minutes (GitHub may delay scheduled runs).

| It does | Detail |
|---|---|
| Guards pull requests | Blocks pull requests from outside the group branches, code without an approved spec, changes outside the group's folder, and module names already taken |
| Finds conflicts | Between group branches, and between each branch and `main` |
| Flags overlap | Specs with similar wording or shared data sources, for a person to judge |
| Tracks progress | Keeps the **Progress board** issue current and notifies maintainers of new problems |

**Limits.** Anyone with write access can push to any group branch, so push only to your own. Once group members are listed in `.github/groups.json`, the bot blocks pull requests from non-members and reports their commits. The automated checks support review; they do not replace it.

## Try the examples

An address in, a printable street tree card out. Needs Python 3.10 or newer and no packages:

```bash
python3 modules/tree-card/card.py "108-05 70 Avenue, Queens"
```

The [agent starter](modules/agent-starter/README.md) needs Python 3.11 or newer and Gemini and E2B keys.

## What is inside

| Path | Contents |
|---|---|
| [`specs/`](specs/README.md) | One approved spec per group |
| `modules/` | One folder per project, plus a blank template and two examples |
| `foundation/` | Optional shared code: dated data copies, NYC address lookup, source-stamped facts, manifest check |
| [`data-sources/`](data-sources/README.md) | Free data and APIs with live check results, open data catalogs and sources to avoid |
| [`examples/`](examples/README.md) | Projects others have built, for inspiration |
| `guide/`, `docs/` | A visual guide; open `docs/index.html` in a browser |
| `.github/` | Checks, the bot and ownership settings |

## Certificate errors

Some Python installs lack a root certificate that city sites use, so a download fails with a certificate error. Keep certificate checking on and point Python at a certificate list that includes it. On macOS:

```bash
security find-certificate -a -p /System/Library/Keychains/SystemRootCertificates.keychain > ~/macos-roots.pem
export SSL_CERT_FILE=~/macos-roots.pem
```

## License

[MIT](LICENSE). Read [CONTRIBUTING.md](CONTRIBUTING.md) before reusing code from another project.
