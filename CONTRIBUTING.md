# Contributing

The [README](README.md) covers the rules and how to submit work.

## Git expectations

- Make and push regular, focused commits as you work. Use clear messages, like `Add source citations to search results`.
- Work on your team branch, open pull requests, and review each other's changes before merging into `main`.
- Keep your branch up to date by merging `main` into it, and test changes before merging. Do not rebase or force push.
- Review your diff before committing. Keep API keys, credentials and local `.env` files out of the repository.
- Use AI to help with Git if needed: splitting changes into commits, drafting commit messages and pull request descriptions, or explaining conflicts. Review the changes and verify the result before pushing or merging.

Need a change outside your folder, such as in `foundation/`? Open an issue.

## Reusing other projects

- No license means you may learn from it, but not copy it.
- MIT and Apache-2.0 code can be used here if you keep its notices.
- Keep GPL and AGPL code in your own repository.

## Maintainers

- List each team's GitHub usernames in `.github/groups.json`. The bot then blocks pull requests from anyone else.
- Alerts go to the usernames in `.github/maintainers.txt`. Approval rights are set in `.github/CODEOWNERS`.
- To rename a team branch, update `.github/groups.json`, the spec file name and both branch rulesets in the repository settings.
- The bot runs from `main` on pull requests, on changes to `main`, and about every 30 minutes.
