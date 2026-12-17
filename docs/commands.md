# Command reference

Run `python3 -m laneorchestrator` from a source checkout or a resolved installed plugin root. Append a command fragment from this page. In an arbitrary workspace, use `$laneorchestrator` in Codex. Every command accepts `--json` for a schema-1 result envelope. Check the inner payload for the routing schema.

## Recommended first-run setup

`setup` is the guided path for a fresh or resumable installation of all 176 bundled profiles: four control profiles plus 172 namespaced specialists.

```sh
python3 -m laneorchestrator setup
```

It requires an interactive POSIX/WSL terminal with both stdin and stdout attached to a TTY. It renders one combined preview, then accepts only `y` or `yes`; empty, negative, interrupted, piped, and redirected input cancel or refuse safely. The preview does not reveal raw plan tokens or approval digests. Control profiles are applied first, specialists second, and final doctor/status verification is required. If specialists fail after control profiles succeed, setup returns `SETUP_PARTIAL` and a later run resumes after the reported conflict is resolved.

For automation, inspection, or CI, the JSON form is deliberately noninteractive and read-only:

```sh
python3 -m laneorchestrator setup --json
```

It returns `SETUP_INTERACTIVE_REQUIRED`, the current readiness snapshot, and the command to run interactively. Native Windows returns WSL guidance. The explicit preview/apply commands below remain the advanced path for operators who need separate lifecycle control.

## Everyday use versus integration

Use `$laneorchestrator` in Codex for a task that should actually be implemented. The commands here inspect state, validate selections or manage local files. None is a replacement for the host’s agent execution.

## Routing v3

In the v0.5.0 source, plain `$laneorchestrator` uses routing v3 by default. The skill passes `--v3` to the CLI. For a direct integration, include that flag to get a schema-3 assignment card. Unversioned `orchestrate` still returns the schema-2 scope card used by the historical `v0.3.0` workflow.

| Command fragment | Effect |
| --- | --- |
| `policy --host-models PATH` | Show supported settings and assignment preferences from a host snapshot. |
| `orchestrate --v3 --objective TEXT [route options] [--session PATH] [--host-models PATH] [--assignments PATH]` | Plan without launching or reserving. Missing host evidence prevents delegation. |
| `orchestrate --v3 --brief --objective TEXT [scope facts] [--json]` | Return a one-line owner decision or `data.summary`. Excludes assignment and discovery inputs. |
| `orchestrate --v3 --brief --objective TEXT [scope facts] --focus TERMS < FILE` | Append [bounded excerpts](routing-v3.md#read-source-during-a-decision) from an authorised source file to human output. |
| `select --card PATH --assignment ID --task ID --session PATH --host-models PATH --request PATH` | Revalidate the card and commit a local reservation before returning launch settings. Use `owner` for preflight without a launch. |
| `usage status --task ID` | Inspect the local task ledger. |
| `usage outcome --task ID --card PATH --request PATH` | Assess host-supplied checks, scope, blockers and review against the final diff. |

Read [v3 routing](routing-v3.md) for input shapes and [the task ledger](ledger.md) for limits, holds and settlement. A successful reservation returns `reserved_for_dispatch` for a worker or reviewer. The host must dispatch once and record the result. The optional [host adapter](host-adapter.md) consumes events through a caller-supplied connection.

## Read-only commands

| Command | Purpose |
| --- | --- |
| `policy [--json]` | Return adaptive presets and model-selection constraints. |
| `usage --ledger PATH --packet ID [--json]` | Assess a [host-supplied snapshot](usage-controls.md) without reserving a launch. |
| `select --decision PATH --host-models PATH --task-kind KIND [--json]` | Validate a host-supported selection; does not launch an agent. |
| `doctor [--json]` | Inspect runtime, configuration, filesystem, and profile readiness. |
| `status [--json]` | Inspect effective configuration and profile state. |
| `version [--json]` | Report package, manifest, and result-schema versions. |
| `route --objective TEXT [--known-area] [--acceptance-criteria] [--files N] [--risk-assessment low\|normal\|high\|unknown] [--json]` | Return a route decision and role availability result. |
| `orchestrate --objective TEXT [route options] [--context TEXT] [--agents-root PATH] [--json]` | Return a schema-2 scope card pending Astra selection; use `--legacy` for the fixed-lane contract. |
| `catalog --query TEXT [--cwd PATH] [--context TEXT] [--skills-root PATH] [--agents-root PATH] [--no-default-roots] [--top-skills N] [--top-agents N] [--unscoped-high-risk] [--json]` | Return bounded capability-index results. |
| `benchmark [--repeat 2..10] [--json]` | Evaluate the committed routing and capability corpora. |
| `voltagent inventory\|status [--json]` | Inspect the bundled pinned VoltAgent specialist pack or its installation state. |

`orchestrate` and `catalog` treat roots and metadata as untrusted input. They do not execute metadata, follow symbolic links, or install a result. In v3, suggestions are separate from assignments.

## Mutating commands

`configure preview --set ROLE.FIELD=VALUE [--json]` creates a preview. `configure apply --token <bound-token> --approval approve:<approval-digest> [--json]` consumes the exact token only after human review and an independently supplied approval for that preview.

`profiles ACTION preview [--json]` and `profiles ACTION apply --token <bound-token> --approval approve:<approval-digest> [--json]` use `ACTION` from `install`, `update`, `adopt`, or `uninstall`. The placeholders are intentionally neither a usable token nor a human-approval event and cannot be used to apply a change.

`voltagent install preview [--json]` prepares the exact 172-profile installation. `voltagent install apply --token <bound-token> --approval approve:<approval-digest> [--json]` installs it only after review. The bundled upstream source is integrity-pinned and MIT-attributed; profiles are namespaced with model and thinking selected per task. Installation refuses partial packs, drift, collisions, and unsafe plan state.

Native Windows supports read-only commands only in this release. Use WSL for configuration or profile mutation. See [compatibility](compatibility.md) and [troubleshooting](troubleshooting.md).

## Schema-2 compatibility

`policy --json` returns the configured selection preset and task preferences. `orchestrate --json` returns a schema-2 scope card with an explicit pending-decision status. `orchestrate --legacy` preserves the old schema-1 fixed-lane card.

Adaptive scope facts include `--change-scope editorial` for inspected non-operational wording changes, `--read-only-task` for diagnosis or review without implementation, and `--require-independent-review` for consequences identified in context or an explicit user review requirement. Editorial scope suppresses lexical escalation only with low-risk, known-area and acceptance facts and a recognizable editorial target in the objective; risk signals remain visible. These are assertions from the invoking host, not permission grants or runtime evidence. See the [selection policy](../skills/laneorchestrator/references/routing-policy.md) for the exact boundaries.

`select --decision <decision.json> --host-models <host-models.json> --task-kind routine --json` validates Astra's decision and returns explicit `model`, `reasoning_effort`, and fresh-context spawn settings. The decision file contains `model`, `reasoning_effort`, and `reason`. The host file maps model IDs to supported thinking levels. Both files are bounded, regular, non-symlink JSON. The CLI cannot authenticate arbitrary caller-supplied host evidence; the invoking host must obtain it from its active capabilities.

Task kinds are `investigation`, `small`, `routine`, `demanding`, and `review`. Optional `--preset` selects `astra-adaptive`, `all-astra`, or `manual`. `--user-override` reflects an actual explicit user choice; it is not a workaround for unsupported settings. A validation success means ready for dispatch, never executed.

`configure preview --set preset=all-astra` previews a persistent preset change. Schema-1 configurations remain readable; reviewed updates write schema 2. Model preferences no longer trigger installed-profile drift.

`voltagent update preview` and `voltagent uninstall preview` expose complete reviewed specialist changes. Their corresponding `apply --token <bound-token> --approval approve:<approval-digest>` phases are bound to that exact action. Update supports the exact legacy pack and recovery of known partial states; user edits are refused.

## Legacy compatibility example

This returns the older deterministic route payload, not an adaptive execution:

```sh
python3 -m laneorchestrator route --json --objective "Fix a README typo" --known-area --acceptance-criteria --files 1 --risk-assessment low
```

An integration that needs the schema-2 scope card can run the following command.

```sh
python3 -m laneorchestrator orchestrate --objective "<task>" --json
```

See the [dispatch contract](../skills/laneorchestrator/references/dispatch.md) for decision-file shape and explicit launch settings. Schema-2 `select --decision` reports `validated_for_dispatch`. The host still needs to run the work.

For a fresh specialist-only installation, these are complete command forms. Apply only after reviewing the exact preview:

```sh
python3 -m laneorchestrator voltagent install preview --json
python3 -m laneorchestrator voltagent install apply --token <bound-token> --approval approve:<approval-digest> --json
```
