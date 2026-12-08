<!-- task-resolver:ack · generated <YYYY-MM-DD> · commit <sha> · edit freely; re-run /task-resolver:ack --refresh to update -->
# Architecture

## The whole

```mermaid
flowchart LR
  U[<caller>] --> A[<entry point>] --> B[<service or module>] --> D[(<store>)]
  B --> X[<external service>]
```

| Part | Responsibility | Lives in |
|---|---|---|
| <component> | <one line> | `<path>` |

## Entry points

| Kind | Entry | Starts at |
|---|---|---|
| <HTTP server / CLI / worker / scheduled job> | <name> | `<path>:<line>` |

## Main flows

### <flow name, e.g. "a request from route to database">

```mermaid
sequenceDiagram
  participant C as <caller>
  participant H as <handler>
  C->>H: <call>
```

<what happens, step by step, with `path:line` at each hop; what happens when a step fails>

## State

| What | Where it lives | Written by | Read by |
|---|---|---|---|
| <data> | <database table / cache / file / queue> | `<path>` | `<path>` |

## External services

| Service | Used for | Called from | In dev |
|---|---|---|---|
| <name> | <…> | `<path>` | <stubbed / sandbox / real> |

## Cross-cutting

- **Authentication and permissions:** <how, where> — `<path>`
- **Errors:** <how they are raised, caught and shown> — `<path>`
- **Logging and monitoring:** <…>
- **Background work:** <…>
- **Configuration and feature flags:** <how they are read; names are in DEVELOPMENT.md>
