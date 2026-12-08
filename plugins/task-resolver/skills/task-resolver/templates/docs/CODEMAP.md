<!-- task-resolver:ack · generated <YYYY-MM-DD> · commit <sha> · edit freely; re-run /task-resolver:ack --refresh to update -->
# Code map

## Tree

```text
<root>/
├── <dir>/        <what it holds>
│   └── <dir>/    <…>
└── <dir>/        <generated — don't edit / vendored / legacy>
```

## Modules

| Module | Responsibility | Depends on | Size |
|---|---|---|---|
| `<path>` | <one line> | `<modules>` | <n files> |

## Interfaces

| Interface | Handler | Notes |
|---|---|---|
| <`GET /path` / command / event / export> | `<path>:<line>` | <auth, side effects> |

## Where to change what

| To change… | Start in | Also touch | Tests |
|---|---|---|---|
| <a kind of change that comes up> | `<path>` | `<path>` | `<path>` |

## Patterns to copy

- <the nearest thing to a template for a new endpoint, model, job, component> — `<path>`
