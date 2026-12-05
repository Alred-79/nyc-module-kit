# NYC Module Kit

**Open-source AI agent projects for New York City.**

Build what you like. Each team works on its own branch, and team changes reach `main` through a reviewed pull request.

## Rules

1. **Use at least two sponsor tools:** [LangChain Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview), [E2B](https://e2b.dev/docs) and [AWS](https://docs.aws.amazon.com).
2. **Ask first** before using someone's personal data or acting on their behalf.
3. **Use only data you are allowed to use.**
4. **Never commit keys or personal data.**

Everything else is your call.

## Data and ideas

- **[The plan](plan/TLDR.md):** start here. What we are building, each team's part, the shared contract and your first week
- **[Your team's spec](specs/):** already approved, at `specs/<your-branch>.md`
- **[254 data sources and APIs](data-sources/SOURCES.md)**
- **[9,279 dataset listings](data-sources/catalog/):** spreadsheets from city, state, New Jersey and U.S. portals
- **[43 example projects](examples/README.md):** for inspiration
- **[What to avoid](data-sources/AVOID.md):** sources that are off limits or need care

## Get started

Each team has one [branch](../../branches). Replace `your-team-branch` below with yours. Branch names are working names and may change.

```bash
git clone https://github.com/Alred-79/nyc-module-kit.git
cd nyc-module-kit
git checkout your-team-branch
cp specs/TEMPLATE.md specs/your-team-branch.md     # fill this in
git add specs/your-team-branch.md
git commit -m "Add our team spec"
git push
```

1. **Send your spec.** Open a pull request into `main` with only that file. Merged means approved. That file is the official version of your idea: to change the idea, change it with another pull request.
2. **Build.** Run `git fetch && git merge origin/main`, then work in `modules/your-module-name/`, using the name from your spec. Add a `README.md`. To start from existing code, copy [`modules/agent-starter`](modules/agent-starter/README.md) and rename `module` in its `manifest.json`.
3. **Ship.** Run the checks, push, and open a pull request.
   ```bash
   python3 scripts/check_modules.py
   python3 scripts/test.py
   ```

Checks on GitHub install no packages and have no API keys, so tests need to run without them.

## Protection and bots

| | `main` | Your team branch |
|---|---|---|
| Push directly | No | Yes |
| Force push or delete | No | No |
| To merge | Maintainer approval, passing checks, up to date, comments resolved | |

- These `main` rules apply to teams, and new commits need a new approval. Maintainers can update `main` directly.
- Collaborators cannot create other branches.
- A bot **blocks** pull requests that lack an approved spec or change files outside the team's folder.
- It also **reports** merge conflicts and overlapping ideas, and tracks each team on the **Progress board** issue.
- Anyone with write access can push to any team branch, so stick to yours.

## Presenting

See [how to present your project](PRESENTING.md) and the [Git expectations](CONTRIBUTING.md#git-expectations).

## Helpful extras

All optional.

| | |
|---|---|
| [Setup notes](STACK.md) | Sponsor tool keys, habits and common errors |
| `foundation/` | Shared code for NYC addresses and dated data |
| [`extras/`](extras/) | A visual guide |

## License

[MIT](LICENSE). Check [reuse notes](CONTRIBUTING.md) before copying code from elsewhere.
