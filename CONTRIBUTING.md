# Contributing

The [README](README.md) covers the rules and how to submit work.

## Tips

- If your branch is behind `main`, merge `main` into it. Do not rebase or force push.
- Need a change outside your folder, such as in `foundation/`? Open an issue.

## Reusing other projects

- No license means you may learn from it, but not copy it.
- MIT and Apache-2.0 code can be used here if you keep its notices.
- Keep GPL and AGPL code in your own repository.

## Maintainers

- List each group's GitHub usernames in `.github/groups.json`. The bot then blocks pull requests from anyone else.
- Alerts go to the usernames in `.github/maintainers.txt`. Approval rights are set in `.github/CODEOWNERS`.
- The bot runs from `main` on pull requests, on changes to `main`, and about every 30 minutes.
