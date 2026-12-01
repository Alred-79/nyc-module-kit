# Contributing

## Claim, build, merge

1. Open a **Claim a module** issue. First claim wins; talk if two ideas overlap.
2. Work on a branch (or a fork), inside `modules/<your-module-name>/`.
3. Keep pull requests small. Change `foundation/` in its own pull request.
4. A pull request needs passing checks and a review from someone outside your group.

## Changing a function others use

Raise your `version` in `manifest.json` when an input or output changes in a way that breaks callers, and say so in the pull request.

## Never commit

Downloaded data, API keys, passwords or anyone's personal information. `data/` and `out/` are ignored by git.

## Reusing other projects

- Check the license first. No license means you may learn from it, but not copy it.
- MIT and Apache-2.0 code can be used here if you keep its notices.
- Do not copy GPL or AGPL code into this repository. Keep that work in your own repository and connect through functions. If unsure, ask.
