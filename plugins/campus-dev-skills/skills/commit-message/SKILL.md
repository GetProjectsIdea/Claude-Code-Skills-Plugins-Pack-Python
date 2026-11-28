---
name: commit-message
description: Write a Conventional Commits message (feat, fix, docs, test, refactor, chore) for the currently staged git changes.
when_to_use: Run manually with /campus-dev-skills:commit-message before committing.
disable-model-invocation: true
allowed-tools: Bash(git diff --staged *) Bash(git diff --staged) Bash(git status *)
license: MIT
---

# Commit message

1. Run `git diff --staged` and `git status --short`.
2. Pick one type: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci` or `chore`.
3. Write a subject line under 72 characters in the imperative mood, for example
   `feat(attendance): add CSV export for monthly report`.
4. Add a short body (wrapped at 72 characters) that says *why* the change was made when it is not obvious.
5. Print the message only. Do not run `git commit` yourself.
