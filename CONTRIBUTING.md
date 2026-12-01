# Contributing

## Spec, build, merge

1. Merge your [spec](specs/README.md) first. It claims your module name.
2. Work only on your group branch, only inside `modules/<your-module-name>/`.
3. Keep pull requests small.
4. If your branch is behind `main`, merge `main` into it (`git merge origin/main`). Do not rebase or force push.
5. Need a change in `foundation/` or anywhere else? Open an issue; a maintainer makes it.

## Branch rules

| Rule | `main` | Group branches |
|---|---|---|
| Direct pushes | Blocked | Allowed |
| Force push and deletion | Blocked | Blocked |
| Pull request with maintainer approval | Required | |
| `check` and `guard` pass, branch up to date | Required | |
| New approval after a new push | Required | |
| All review comments resolved | Required | |

No other branches can be created. GitHub cannot limit a branch to one group's members in this repository, so push only to your own branch; the bot reports outside commits once group members are listed.

## The bot

It runs from `main` on every pull request, every change to `main`, and about every 30 minutes.

- **guard** blocks pull requests that break the rules above.
- It reports merge conflicts and specs that look alike (by shared words and data sources, so read both).
- It updates the **Progress board** issue and mentions maintainers when something new needs attention.

Maintainers: list each group's GitHub usernames in `.github/groups.json`, and who gets alerts in `.github/maintainers.txt`.

## Changing a function others use

Raise your `version` in `manifest.json` when an input or output changes in a way that breaks callers, and say so in the pull request.

## Never commit

Downloaded data, API keys, passwords or anyone's personal information. `data/` and `out/` are ignored by git.

## Reusing other projects

- Check the license first. No license means you may learn from it, but not copy it.
- MIT and Apache-2.0 code can be used here if you keep its notices.
- Do not copy GPL or AGPL code into this repository. Keep that work in your own repository and connect through functions. If unsure, ask.
