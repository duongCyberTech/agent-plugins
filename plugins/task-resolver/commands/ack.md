---
description: "Acknowledge the project: scan the source code, confirm what was found with you, then package the project's knowledge into docs/ as general context for every later task and session"
argument-hint: "[paths or areas to focus on] [--refresh] [notes]"
disallowed-tools:
  - Bash(git add *)
  - Bash(git commit *)
  - Bash(git checkout *)
  - Bash(git switch *)
  - Bash(git restore *)
  - Bash(git reset *)
  - Bash(git revert *)
  - Bash(git rebase *)
  - Bash(git merge *)
  - Bash(git cherry-pick *)
  - Bash(git stash *)
  - Bash(git push *)
  - Bash(git pull *)
  - Bash(git clean *)
  - Bash(git rm *)
  - Bash(git mv *)
  - Bash(git tag *)
  - Bash(git apply *)
  - Bash(git branch -d *)
  - Bash(git branch -D *)
---

Invoke the **task-resolver** skill with the Skill tool (`task-resolver:task-resolver`). Only if that fails, read `${CLAUDE_PLUGIN_ROOT}/skills/task-resolver/SKILL.md`. Its paths and non-negotiables apply throughout.

Then follow `${CLAUDE_PLUGIN_ROOT}/skills/task-resolver/stages/ack.md`. It has three steps, and the second one ends the turn:

1. **Scan.** Read the source code, not just the README: stack, layout, entry points, modules, data model, interfaces, tests, tooling and conventions. Every finding carries the `file:line` it came from; what you couldn't check is marked *inferred*. Write the findings and the questions to `.claude/workflows/ack/`. **Write nothing under `docs/` yet.**
2. **Confirm with the user.** End the turn with the confirmation block: a short summary of what the project is, the facts that need a yes or a correction, the questions only a person can answer (purpose, users, what is legacy, what must never be touched), and what will be written where. Then stop. Only a real user message confirms.
3. **Package.** After the answer, write the docs set into `docs/` at the repo root from the confirmed findings, with `docs/CONTEXT.md` as the entry. Never overwrite a file this command didn't write, and never put a secret in a doc.

- If `.claude/workflows/ack/STATE.md` says the confirmation is waiting and the user's message answers it, go to step 3. If it doesn't answer it, restate the block in a few lines and stop.
- `--refresh`, or docs that already carry the ack marker: update what changed since the last run instead of starting over.
- This command works with no task, and beside a task in progress without touching it. It changes no source file and runs no git command that changes state.

Arguments: $ARGUMENTS
