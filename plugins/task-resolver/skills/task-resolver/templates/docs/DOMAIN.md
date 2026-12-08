<!-- task-resolver:ack · generated <YYYY-MM-DD> · commit <sha> · edit freely; re-run /task-resolver:ack --refresh to update -->
# Domain

## Glossary

| Term | Means | In the code |
|---|---|---|
| <term> | <meaning> *(confirmed by the user / assumed)* | `<model, enum or table>` |

## Entities

```mermaid
erDiagram
  <ENTITY_A> ||--o{ <ENTITY_B> : "<relation>"
```

| Entity | What it is | Key fields | Defined in |
|---|---|---|---|
| <name> | <one line> | <fields that carry meaning> | `<path>` |

## Statuses and lifecycles

| Entity | States | Transitions | Enforced in |
|---|---|---|---|
| <name> | <a → b → c> | <what moves it> | `<path>:<line>` |

## Business rules

- <rule, in plain words> — enforced at `<path>:<line>` <(or: not enforced in code, stated by the user)>
