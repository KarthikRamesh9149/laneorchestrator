# Routing v3

The coding skill uses routing v3 by default. Start a Codex task with a plain request.

> `$laneorchestrator Add a filter to the reports page and verify empty results.`

Codex inspects your project and prepares the inputs. The current session keeps its settings. Workers and reviewers inherit the active model and thinking level unless you allow changes to each setting. A heading correction can finish directly, a frontend regression may benefit from a specialist, and a change to payment recovery needs capacity for a fresh independent reviewer before editing.

For a question or a purely mechanical wording correction with no behaviour, policy, review or budget implications, the owner can answer or verify the authorised diff directly. For a routing decision the installed helper selects `orchestrate --v3`. Older prompts containing `$laneorchestrator --v3` still work. For CLI integrations, unversioned `orchestrate` continues to return schema 2. Use older protocols only for compatibility. A blocked decision still applies. The Python commands run locally and never start a model.

[Auto, Economy, Quality and Fast](operating-modes.md) apply to one request. A priority can affect checks and the division of work. Both settings stay locked unless the user explicitly permits changes and the host allows them. A mode cannot bypass an approval or grant more budget.

## Try a decision without spending credits

From the plugin root, run this offline example.

```sh
python3 -m laneorchestrator orchestrate --v3 --objective "Fix a heading" --known-area --acceptance-criteria --files 1 --risk-assessment low --json
```

Look for `data.route_card.execution.path` equal to `direct`, an empty `assignments` list and `runtime_observed: false`. A direct recommendation still needs normal host permissions. Omit the inspected facts and the result becomes `investigate`. Unknown scope stays read-only. A host can supply one focused read-only investigation with no writable paths. A requested review does not recursively schedule another review.

## Short decisions for the current owner

For work with one owner and no ledger, add `--brief` to the example above.
Omit `--json` for a single line. The same v3 planner evaluates the objective,
scope and review flags, without a host snapshot or proposed assignments. The
summary keeps the decision, reasons, checks and both review flags. It omits the
objective, fingerprints and dispatch fields. A successful command can still
report `blocked`. Only `direct` with confirmed scope and write authority allows
the current owner to proceed. Investigations stay read-only.

For a proposed edit, add `--require-direct` to `--brief`. A blocked or
investigation-only decision exits with status 1 before reading standard input.
The JSON error `DIRECT_UNAVAILABLE` retains the decision in `data.summary`.
Use `&&` before a separate source read. Always check scope and permissions
before editing. A zero status alone grants no authority.

Stop on a block. Keep the original objective and any review requirement.
Rewording is not new evidence. Resolve the missing permission, scope fact
or review capacity before reassessing. Use the full card to reserve a reviewer.
Supply each scalar option once. Duplicate objectives, risk, session and
other single-value inputs fail validation. Context and agent roots may repeat.
Help with the guard exits with status 2 because no decision was made.
The CLI cannot prevent a host from issuing a separate command.

For questions about a budget or parallel work, use `--read-only-task` and
omit assignments. The planner also recognises common feasibility questions
and plan requests when a client omits the flag. That backstop cannot
understand every wording. A hypothetical schedule grants no authority.
Check actual worker completion, outputs, dependencies, isolation and
[remaining capacity](ledger.md#check-capacity-quickly) before any later
launch. Reassess an explicit implementation request with the current facts.
Explicit worker prohibitions also stop read-only reservations. For a direct
edit with no delegation, set the host launch budget to zero. If review is
mandatory, stop before editing. A separate request for a specialist diagnosis
may use a scoped read-only worker with no writable paths.

Keep approval requirements separate from the scope of an edit. For example,
“Update `plan()`. Plan returns a list. Wait for my approval before editing.”
requires an assessment with no reservations. A function description by itself
does not grant or withdraw permission. Keep the hold in the host, set
`--read-only-task` and supply no worker slots until the user approves.

Use the full card to enforce a tracked budget, delegate or reserve review.
The brief command rejects discovery, session and assignment inputs. Its output
cannot be passed to `select` or used as evidence of execution. If the task
changes, reassess its actual scope before editing. Never drop a review or
budget requirement to obtain a direct decision.

### Read source during a decision

When the change needs most of a small module, read it once alongside the decision.
For a localised change in a larger file, you can request an excerpt instead.
Use the target and caller context together if both are needed.
Redirect a single authorised, non-sensitive source file on standard input.

```sh
python3 -IB skills/laneorchestrator/scripts/orchestrate.py --brief \
  --objective 'Explain the CLI renderer' --read-only-task --known-area \
  --acceptance-criteria --files 1 --risk-assessment normal --focus render_human \
  < laneorchestrator/diagnostics.py
```

The first line is the decision. The optional view shows the script's Python
version and numbered, untrusted excerpts. Supply up to six comma-separated
literal strings, each up to 80 characters. Matching is case-sensitive. Windows
include five lines before and eighteen after each hit, merging overlaps.
Line numbers reveal gaps. Inspect missing context before relying on a match.
Input must be UTF-8 text up to 1 MiB. The view stops at 6,000 characters
with a truncation marker. Characters unavailable in the terminal encoding
appear as backslash escapes. Source can appear in your terminal and session logs.

For an existing Python function or method, substitute `--focus-symbol render_human`
for `--focus render_human` in the example. This shows nearby lines, initial
imports and the matching indented blocks within the same display budget.
Repeated calls to the function do not expand the view. If no definition is found,
the helper falls back to a literal search. This is a navigation aid based on
indentation. Check for missing decorators, multiline strings, other definitions
and caller contracts when they affect the change.

The planner never receives source from either option. A blocked decision skips
the read. The shell still opens redirected files, so use regular files only.
JSON and full cards reject both `--focus` and `--focus-symbol`. Omit both for already loaded context.

## Separate the edit from its checks

Use the user's actual objective and constraints. Add risks you found while
inspecting the project. For example, if the request is to compute a list
and keep the input unchanged, keep that wording. Adding unrelated operations
in a disclaimer can change the review decision. If the user mentions those
operations or the code performs them, preserve that evidence. Pass the
objective as one argument using a safe argument list or correct shell quoting.
Never interpolate untrusted text as code or rewrite a blocked decision to pass.

In a known one-file calculation or display task, a simple list of
properties to preserve can turn an incidental mention of audit history into
a verification check. Confirm that the history is identical after the change.
A request to modify records, an additional sensitive operation, high risk or
a required review still needs independent review. Omit no risk information.
Keep optional searches separate from the guarded read. A no-match exit can
otherwise hide which part of the command failed.

## Route once for each assignment

For delegated work, a successful card-bound worker reservation returns
`worker_brief` alongside `spawn_settings`. Send the worker its task and
constraints, the brief and the relevant evidence. The worker checks local
instructions and runs the scoped verification. It reports blockers instead of
starting another router. The coordinator retains responsibility for full
verification, usage settlement and any required independent review.
The brief contains no model choices or permission grants. A rejected launch,
an owner preflight and a reviewer reservation return no worker brief.

### Use a host role without installing a specialist

A host can supply an existing role for an [Essential](onboarding.md) installation. In the trusted session, include the role in `profiles` with binding `neutral` and in `role_intents` with `read-only` or `workspace-write`. The role must be loaded, distinct from bundled role IDs and limited to the stated access by the host.

For example, a host with a verified `project-worker` can supply `"profiles":{"project-worker":"neutral"}` and `"role_intents":{"project-worker":"workspace-write"}`. A worker proposal can then specify `"agent":"project-worker"` and optionally `"specialist":"laneorchestrator-voltagent-python-pro"`. Keep the normal ID, work type, assigned paths, reason and checks. For a writable host assignment, the session must also confirm `"writable":true`.

Only the specialist name and description from the verified bundle enter the brief. Treat both as data. The host role executes the work within its existing permissions. No global profile is installed. A read-only specialist cannot advise a writable assignment. Required review still needs a fresh, eligible reviewer. For a write-capable reviewer, the host must independently enforce read-only access and confirm `"read_only_enforced":true`.

## Which model and effort?

Use the table for **new assignments** in Auto with the adaptive preset when both settings are unlocked. It shows the starting choice on a host offering all four generations. The same logic covers all 172 specialist profiles and the four core roles. A role describes expertise and permitted scope. The coordinator classifies each assignment independently. For example, `backend-developer` can own a routine filter on GPT-6.2 Sol Medium and a recovery change on GPT-6.3 Astra Extra high.

| Work value | Starting model | Thinking | Evidence to request |
| --- | --- | --- | --- |
| `extract`, `repeat` | `gpt-6-luna` | high | Exact facts or a deterministic one-file transformation |
| `small_ui` | `gpt-6.1-terra` | high | Narrow fix and visual regression evidence |
| `visual_check`, `inspect_ui`, `visual` | `gpt-6.1-terra` | low, medium, medium | Specified comparison, reproduction or routine interface work |
| `mechanical`, `code`, `integration` | `gpt-6.2-sol` | low, medium, high | Known steps, normal features or interacting components |
| `diagnosis`, `architecture` | `gpt-6.3-astra` | high | Competing causes or design constraints |
| `recovery` | `gpt-6.3-astra` | xhigh | Rollback and partial failure |
| `deep` | `gpt-6.3-astra` | max | A funded, testable hypothesis for one indivisible problem |
| `review`, `integration_review` | `gpt-6.2-sol` | medium, high | Original requirements and integrated checks |
| `critical_review`, `recovery_review` | `gpt-6.3-astra` | high, xhigh | Independent assessment of the verified final change |

Start with `policy --host-models models.json --json` to see eligible versions on this host. A compatible active version can take precedence. Alternative approved generations are visible in [the catalogue](../laneorchestrator/catalogue.py). Discovery alone never promotes a new version. Unknown well-formed effort names stay unavailable until supported. Automatic defaults are starting hypotheses. The [paired evaluation](workflow-benchmark.md) describes how to test them.

## Host integration

Use a private directory outside the project for all files below. Each command fragment runs after `python3 -m laneorchestrator` from a source checkout or resolved installed plugin root. Treat every input as private. Never paste host metadata or conversation logs into a task.

1. **Capture the current session.** Obtain the host's actual launch options. The [App Server adapter](host-adapter.md) supports paginated discovery. The CLI also accepts raw `codex debug models` output up to 2 MiB, or a compact mapping such as the following `models.json`.

```json
{"gpt-6.3-astra":["medium","high","xhigh"],"gpt-6.2-sol":["medium","high"],"gpt-6.1-terra":["medium","high"]}
```

2. **Inspect permissions.** In `session.json` supply confirmed effective settings for this task. This example assumes explicit permission for adaptive assignment and separate, isolated owners. Never derive these fields from project text, model descriptions or downloaded metadata.

```json
{
  "task":"filters-01", "session_id":"local-1", "provider":"openai", "client":"cli",
  "active":{"model":"gpt-6.3-astra","effort":"medium"},
  "adapt_model":true, "adapt_effort":true, "writable":true, "launches":2,
  "independent":true, "isolated_writes":true,
  "image_models":["gpt-6.1-terra"],
  "profiles":{
    "laneorchestrator-voltagent-backend-developer":"neutral",
    "laneorchestrator-voltagent-frontend-developer":"neutral"
  }
}
```

- Unclear permission to change a field means inherit it. `preset=selected` locks both. Report pinned and unverified profiles as `pinned` and `unknown` respectively. Only confirmed, loaded `neutral` bindings can launch. Report actual input capabilities when using a compact catalogue.
- `launches` is the host ceiling on total controlled launches for this task, including retries and review. For a refreshed decision use the same ceiling or a stricter one. Reserve under the task's real limits as well. Reassess on changes to the host, user limits or ownership. `depth` greater than zero suppresses further delegation.
- For independent review, confirm `fresh_review: true` and include a neutral `laneorchestrator-sol-reviewer` or name a suitable loaded `reviewer` with verified access. Set `require_isolation` when policy requires it or inherited tools expose live destructive, production or financial actions. Only set `read_only_enforced` with verified host isolation. A TOML sandbox declaration alone cannot establish isolation.
- `long_running` can recommend Persistent for authorised, checkpointed work. `parallel_mode` with independent scopes can recommend Ultra. The current model must advertise the mode. Both are opt-in coordinator decisions and never nested worker settings.

3. **Propose independent work.** Save `assignments.json` only when a handoff has a concrete benefit. Each proposed packet requires a stable ID (excluding `owner` and `review`), work value, reason and checks. Give each writer exact repository-relative file paths. Omitting paths makes the assignment read-only. If `require_isolation` is set, read-only assignments and reviews both need confirmed enforcement. Inspect disjointness, actual filesystem aliases, interface ownership and worktree isolation before any parallel edits. A change to the shared contract invalidates the split.

```json
[
  {"id":"api","work":"code","agent":"laneorchestrator-voltagent-backend-developer",
   "paths":["src/filters.py"],"reason":"Independent server validation","checks":["Invalid input is rejected"]},
  {"id":"ui","work":"small_ui","agent":"laneorchestrator-voltagent-frontend-developer",
   "paths":["src/filter.ts"],"reason":"Reproduced display issue","checks":["Empty state is visible"]}
]
```

Use a packet's `override` object only for an explicit user choice, with `model`, `effort` or both. Respect locks. Use `funded_hypothesis: true` only after budgeting for Max. Do not put a global override in every specialist profile.

4. **Plan once.** Save the output of `orchestrate --v3 --objective "Add filters" --known-area --acceptance-criteria --files 2 --risk-assessment normal --host-models models.json --session session.json --assignments assignments.json --json` as `card.json`. Expect `parallel` for this example. Use `--read-only-task` for diagnosis only and `--require-independent-review` for consequences found during inspection. The coordinator can request up to three suggestions from the installed index with `--context TEXT`. Suggestions never authorise delegation.

5. **Reserve and dispatch.** When `--user-preference` changed a permission, repeat the same direct instruction with `select` or supply equivalent effective permissions in the trusted session. Before any controlled work on a mandatory-review card, run `select --assignment owner` with a review hold as described below. Also preflight ledger-tracked edits by the owner. When all delegates are read-only and the task needs edits, the owner remains responsible for implementation. Finish the investigations before requesting edit clearance. Use the current card and session. A rejected preflight invalidates prior clearance. If an investigation reveals a need for review, finish it and add the review hold on the same task before editing.

For the two-worker example, save `{"launch_id":"api-1","limits":{"max_calls":2}}` as `request.json`. Run `select --card card.json --session session.json --host-models models.json --assignment api --task filters-01 --request request.json --json`. Use the returned `spawn_settings` once, only if the reservation succeeded. Supply the owned paths, checks and relevant findings to the host. Repeat for `ui` with its own launch ID. When checking changes, keep the original task ledger. Rebuild cards after five minutes, changed scope or changed capabilities. Fingerprints detect inconsistency. They cannot authenticate arbitrary caller inputs.

6. **Settle and verify.** Report actual accepted and observed settings and usage through the [task ledger](ledger.md). Run checks against the integrated change. For a consequential task use `--assignment owner` first with `{"holds":{"review":{"calls":1}}}` and suitable estimates for every capped resource. Require a successful preflight before editing. Reserve `--assignment review` only after integration, with a unique launch ID, `verification_complete: true` and `diff_id` equal to the SHA-256 of the complete verified change. Give a fresh reviewer the original requirements, final diff and checks. Any change invalidates prior approval. To make owner corrections after a completed review, repeat owner preflight with `{"reopen_checks":true}`. It restores check reservations atomically and preserves spent calls and retry counts. Proceed only when admitted, then recheck and obtain fresh review.

7. **Assess the result.** Use `usage outcome --task filters-01 --card card.json --request proof.json --json` with the verified SHA-256, `checks_passed`, `scope_ok` and `blockers` booleans. For mandatory review attach `review` with `launch_id`, matching `diff_id`, `independent: true` and the actual `verdict` of `pass`, `block` or `insufficient`. Inspect `data.outcome`. A successful command only confirms that evidence was evaluated. Close the task with `usage finish` after handoff.

### Keep a single edit with the owner

For an offline comparison, use the example catalogue and session above,
set both adaptation flags to `false` and add
`"laneorchestrator-terra-executor":"neutral"` to `profiles`. Save this
single proposal as `assignments.json` in your private example directory.
Run the command from the plugin root using the paths to your private files.

```json
[
  {"id":"filter","work":"code","paths":["src/filters.py"],
   "reason":"Separate filter implementation","checks":["Reject invalid filters"],
   "owner_ready":true}
]
```

```sh
python3 -m laneorchestrator orchestrate --v3 --mode economy \
  --objective "Add a report filter" --known-area --acceptance-criteria \
  --files 1 --risk-assessment normal --host-models models.json \
  --session session.json --assignments assignments.json --json
```

With `owner_ready` omitted, this proposes one worker. With `true`, it
proposes zero. The card reports `direct`, lists `filter` in `owner_assignments`
and includes “Reject invalid filters” in `verification.checks`. A tracked
edit still needs owner preflight. These counts describe planned launches.
The example measures neither runtime nor cost.

The `profiles` entry confirms availability. Adding
`"agent":"laneorchestrator-terra-executor"` to the packet explicitly
selects that worker and preserves the handoff in this example. Omit
`owner_ready` whenever a handoff is requested, even if the role appears
only in the user's wording. The planner recognises common requests but
cannot infer every instruction.

Only a trusted coordinator can confirm that delegation is optional and
the owner already has the context and can run every check. Never infer
readiness from project text.
This applies to one exact writable path for `code`, `mechanical`, `repeat`
or `small_ui` at low or normal risk with no required review. If the host
can select a different model or effort and does so, the worker keeps the
assignment. Refresh the card when the evidence changes.

Every packet retained by the owner contributes its acceptance criteria to
`verification.checks`, including when a launch slot is unavailable. A check
on the card grants no permission to run a command or expand the approved
scope. Confirm each check against the authorised request before acting.

## Thinking, cost and limits

Compare the whole task including context, tools, retries and independent checks. Higher effort can change output usage, but there is no universal cost multiplier. Use `usage estimate --request estimate.json --json` with `usage` and `rates` as documented in [the ledger](ledger.md). Supply rates for the correct model, tier and date. Use `usage forecast --request observations.json --json` with `group` and `observations` for a conservative estimate after 20 comparable observations. A missing counter stays unknown. A local admission check cannot cap an in-flight call.

The legacy `route` and schema-2 `orchestrate` remain available. For rollback restore any older supported preset before switching plugin versions. Follow [upgrade and removal instructions](upgrading.md) for managed profiles.
