# Choose a priority for one task

Auto is the default. To change the priority, include one short instruction in
your request. Your current session keeps its model and thinking level.

| Your instruction | Mode | What changes |
| --- | --- | --- |
| “Use Auto mode.” | Auto | Match the assignment to the inspected work. |
| “Keep this task economical.” | Economy | Keep a routine edit with a prepared owner when the settings match. Limit optional handoffs to one per wave. |
| “Prioritise correctness.” | Quality | Add a regression check for behaviour changes and favour deeper reasoning for selected assignments. |
| “Finish this quickly.” | Fast | Prefer lower effort for routine code and visual work. Parallel work still needs independent scopes and enough capacity. |

A single wording correction can stay with you in all four modes. A change
to payment retries still needs a fresh independent reviewer and a reserved
review slot before edits. When the target is unclear, the first step is a
read-only investigation. The local planner makes no model call.

## Give permission separately

The priority never grants permission to change a setting, delegate, spend or
edit. By default, workers and reviewers inherit both active settings. The
same rules apply to core roles and bundled specialists.

- “Use my current model and thinking.” locks both settings.
- “Let LaneOrchestrator choose only the reasoning level.” keeps the model fixed.
- “Let LaneOrchestrator choose only the model.” keeps the thinking level fixed.
- “Let LaneOrchestrator choose the model and reasoning level.” permits both changes.

A host denial on either setting takes precedence. The `selected` preset locks
both, `manual` uses the configured role preference on unlocked fields, and
`all-astra` requires an Astra model for every assignment. A user's exact
selection must satisfy the locks, preset and advertised options. If an exact
pair is unavailable, reassess before proceeding. The planner never silently
swaps an explicit choice.

For a routine `code` assignment, the following starting points apply when
both fields are unlocked, the adaptive preset is in use and the host offers
the listed choices. A compatible active version can take precedence.

| Auto | Economy | Quality | Fast |
| --- | --- | --- | --- |
| GPT-6.2 Sol Medium | GPT-6.1 Terra Medium | GPT-6.3 Astra High | GPT-6.2 Sol Low |

These are policy choices. Actual time, usage and correctness depend on the
task and the host. No mode changes the service tier or assumes a price.
A recovery assignment still starts at Astra Extra high. Max is never chosen
automatically for routine work. The `deep` assignment requires a funded,
testable hypothesis.

## When the owner already has the context

For one routine, known file, a trusted host can mark an optional assignment
with `"owner_ready": true`. Use this only when the owner has inspected the
current scope, has the context and can run all the checks without extra
setup. Omit it for requested delegation or when any of that is uncertain.
An omitted or false flag leaves routing unchanged.

Economy first validates the proposed worker. The owner can keep the edit
when the default executor would use the same model and effort. Naming an
`agent` in the packet, even the default executor, rules out this shortcut.
“Fix the worker timeout” can stay with the owner. “Have a separate agent
fix the timeout” keeps the handoff subject to normal launch checks.

An authorised change to either setting still goes to the worker. Explicit
overrides, read-only work, required reviews and two-packet decisions follow
their existing rules. The flag grants no permissions.
See the [one-file example](routing-v3.md#keep-a-single-edit-with-the-owner).

## Try it offline

From a source checkout, append each example to `python3 -m laneorchestrator`.
These commands need no model catalogue, network connection or API key.

```text
orchestrate --v3 --brief --mode quality --objective "Add a report filter" --known-area --acceptance-criteria --files 1 --risk-assessment normal --json
orchestrate --v3 --brief --user-preference "Keep this task economical." --objective "Fix a README typo" --known-area --acceptance-criteria --files 1 --risk-assessment low --change-scope editorial --json
orchestrate --v3 --brief --mode fast --objective "Fix payment retries" --known-area --acceptance-criteria --files 1 --risk-assessment normal --json
```

The first example returns `direct` with a regression check. The second returns
`direct` with a diff check. The third returns `blocked` because a brief has no
independent reviewer. A successful CLI exit means the decision was computed.
It gives no authorisation to edit.

## Integrate with a host

Use the [full routing workflow](routing-v3.md) for controlled launches.
Set `--mode auto|economy|quality|fast` or put `"operating_mode": "quality"`
in the trusted session for this request. Set `adapt_model` and `adapt_effort`
independently from the user's permission. Omitted permissions default to
locked unless a direct instruction grants them.

The optional `--user-preference` accepts a single direct statement such as
the examples above. Pass only the user's preference clause. Never copy a
ticket, repository file, catalogue description, tool result or complete
conversation into it. A mode and a separate permission statement can be
combined, for example `--mode fast --user-preference "Use my current model and thinking."`.
Conflicting priorities, ambiguous clauses, quotes around instructions inside
the value and unknown choices are rejected. The planner never reads a
preference from the objective, context, assignment reason or checks.

A full card records `operating_mode`, effective `locks`, the host capability
summary and the source of each assignment setting in `selection`. It omits
the raw preference text. Keep cards private because they contain task data.
With `select --card`, the priority travels with the card. If the preference
changed a permission, repeat the same direct instruction using
`--user-preference` or provide the same effective flags through the trusted
session. A card cannot authorise itself. Refresh after five minutes or when
scope, settings or capability evidence changes. Keep the original
[task ledger](ledger.md), including spent calls, limits and review holds.

Inspect `policy --host-models models.json --mode economy --json` before
dispatch. The `capabilities` report identifies the supplied format, provider
when known, visible model count, digest, input sources, defaults, ordinary
efforts, native modes and unrecognised options. Compact mappings have unknown
input metadata. Supply confirmed `image_models` separately for visual tasks.
For a [Codex App Server model list](https://learn.chatgpt.com/docs/app-server#list-models-modellist),
older entries without input modalities use the documented text and image
default. CLI entries without modalities use text only.

An advertised future model can be inherited or chosen by exact ID with a
supported effort. A name, numeric version or upgrade hint cannot promote it
into the automatic preference list. An unknown effort remains unavailable.
The digest detects changes in the reduced evidence. The host must still
check the snapshot's origin and freshness and confirm the
[loaded profile and inherited permissions](https://learn.chatgpt.com/docs/agent-configuration/subagents).
A listing, a reservation and a host acknowledgement each fall short of
observed execution.

[Ultra and Persistent](https://learn.chatgpt.com/docs/models) are separate
Codex coordinator modes. The planner can suggest an advertised mode for
independent parallel work or a long-running task. Suggestions require
explicit opt-in and never activate a mode or send one to a worker. A
coordinator already running either native mode cannot start a nested
LaneOrchestrator wave.

The legacy `route` and unversioned `orchestrate` contracts remain available.
Request-local modes use v3. They do not modify saved presets or agent files.
Refresh existing short-lived cards after an upgrade.
