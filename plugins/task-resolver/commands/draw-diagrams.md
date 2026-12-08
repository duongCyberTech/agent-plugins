---
description: "Draw diagrams with the archify skill: explorable HTML plus SVG for the plan's sub-tasks, or for anything you describe. Give the diagrams as a list (flow, sequence, erd, architecture, …). Needs archify; without it, recommends the install and changes nothing"
argument-hint: "[list of diagrams] [--subtask <NN,…> | --overview] [notes]"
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

Invoke the **task-resolver** skill with the Skill tool (`task-resolver:task-resolver`). Only if that fails, read `${CLAUDE_PLUGIN_ROOT}/skills/task-resolver/SKILL.md`. Its paths, non-negotiables and STATUS protocol apply throughout.

Then follow `${CLAUDE_PLUGIN_ROOT}/skills/task-resolver/stages/draw-diagrams.md`:

- **Check archify first.** It has to be available in this project: the `archify` skill in this session's skill list, or its folder under `.claude/skills/`, `.agents/skills/` or `~/.claude/skills/`. If it isn't, say so, recommend the install from the playbook, and stop. Never install it yourself.
- **The list** is comma- or space-separated (`flow,sequence,erd`). With no list, use STATUS → *Plan format*'s diagrams (default `flow`). The playbook maps each name to an archify diagram type.
- **Scope.** With a plan in the workspace, draw the listed diagrams for every sub-task (`--subtask 02,05` narrows it; `--overview` draws only the plan's *Shape of the change*). With no task, draw what the notes describe.
- Draw from the plan's Mermaid blocks and the real code. Every node is a real file, function, table, endpoint or service. Output goes under `planning/diagrams/`, never into the repo's own folders.
- This is a view, not a stage: it passes no gate and edits no plan file. If drawing shows the plan is wrong, stop and say so.
- Use archify **only to draw**. Its offers, update notices and install prompts don't hold the task up and never trigger an install.

Arguments: $ARGUMENTS
