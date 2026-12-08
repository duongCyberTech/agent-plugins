# NN — <title>

**Task title:** <sub-task title, as in the plan>
**Branch:** `<from .git/HEAD when the work was done>` <(repo / root, if not `.`)>

## Description

<what changed and why, with `file:line`; the order of operations if it matters, and why>

## Verification

```
<command>
<result line: N runs, N assertions, 0 failures, 0 errors, 0 skips>
```

## Review

**Reviewer:** <`superpowers:requesting-code-review` / fresh subagent / self-review (not independent): why>
**Scope:** <the files reviewed — this sub-task's only>

| # | Severity | Finding | Outcome |
|---|---|---|---|
| 1 | <Critical / Important / Minor> | <what, with `file:line`> | <fixed at `file:line` / noted / rejected: reason / Stop point> |

<"No findings" if the table is empty. Tests after the fixes: command and result line>

## Issues

- <every departure from the plan, and why>
- <traps hit — so nobody re-derives them>
- <things flagged but not fixed, with the reason>
