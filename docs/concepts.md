# Concepts

## One owner for each task

The current Codex session owns the outcome. It checks the request against the project, decides whether another agent would help and verifies the combined result. A clearly bounded wording fix can stay with one owner. Uncertain scope calls for read-only investigation. Consequential implementation needs a fresh independent reviewer and reserved review capacity before edits.

A route card records the scope, decision and required checks. The host controls which agents can run, where they can write and what tools they can use. Metadata can influence a shortlist but cannot grant permissions, extend the task or waive review.

## Routing v3

In v0.6.1, `$laneorchestrator` uses [routing v3](routing-v3.md) by default. A short decision can suffice for bounded work. The full card supports tracked budgets, up to two independent worker assignments at a time and separate review. A blocked decision stops the affected work, even if the CLI successfully calculated it.

A role describes expertise. A worker's model and reasoning effort inherit the active session settings by default. The user can permit changes to either field independently. A [priority](operating-modes.md) influences the task plan and unlocked choices. Ultra and Persistent are separate, opt-in host modes.

The [ledger](ledger.md) reserves capacity before a controlled launch and records results afterwards. Keep the proposed choice, host acknowledgement, observed runtime settings and verified task outcome separate. Missing evidence remains unknown.

## Optional specialists

LaneOrchestrator bundles 172 specialist profiles from a [pinned MIT-licensed source](../NOTICE). [Essential](onboarding.md) works with no global profile installation. There are two ways for a specialist to help.

- An activated, host-loaded specialist can receive a bounded assignment when its model binding and permissions are compatible.
- A trusted host can supply an existing model-neutral role with explicit read or write scope. A worker using that role can receive a bundled specialist's name and description as guidance. The host role still owns the assignment.

Discovery reads bounded metadata and skips symbolic links. The setup recommendations use top-level filename metadata. Neither operation installs a profile. If an optional specialist is unavailable, the owner reassesses what it can do directly. A missing mandatory reviewer still blocks implementation.

## Preview and apply

Configuration and profile changes use an exact preview. Changes require human approval and an unexpired bound token with the matching `approve:<approval_digest>` value. A preview can create private review files before any destination changes. A changed, expired or replayed plan requires a fresh review. See [configuration](configuration.md) and [removal](removal.md).

## Schema-2 compatibility

Unversioned `orchestrate --json` returns a scope card with the status `awaiting_astra_decision`. It describes risk signals, role evidence, relevant specialist metadata and selection policy. Astra supplies a decision and `select --decision` validates the model and effort. The host performs execution.

| Task | Starting policy | Thinking |
| --- | --- | --- |
| Small, clearly scoped changes | Astra chooses Luna or Terra | High |
| Routine implementation | Astra chooses Sol or Terra | Chosen from supported levels |
| Demanding implementation | Prefer Astra | Chosen by Astra |
| Investigation and independent review | Chosen by Astra | Chosen by Astra |

Explicit choices and supported presets can change these starting preferences. The historical `route` and `orchestrate --legacy` interfaces retain their fixed-lane contract. See [legacy examples](examples/legacy/normal-feature.md) for those payloads.
