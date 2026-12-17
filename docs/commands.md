# Command reference

In your project, use `$laneorchestrator` for coding and `$laneorchestrator-setup` for installation checks. Run `python3 -m laneorchestrator` from a trusted source checkout or resolved installed plugin root to call the module directly. Append a command fragment from this page. The outer JSON envelope uses schema 1. Inspect the inner payload for the routing schema.

## Check the plugin

```sh
python3 -m laneorchestrator version --json
python3 -m laneorchestrator doctor --essential --json
```

The Essential check covers the interpreter, platform, bundled files, paths, configuration and discovery. It skips the CLI version probe and global agent checks. Use `status --essential --json` and `activate status --json` to inspect existing controls and specialists separately.

## Optional specialist activation

| Command fragment | Effect |
| --- | --- |
| `activate status [--project PATH] --json` | List bundled IDs, groups, recommendations, installed profiles, legacy matches and conflicts. |
| `activate preview --tier essential --json` | Propose zero changes. Creates no plan and keeps existing files. |
| `activate preview --tier recommended --project PATH --summary --json` | Suggest up to eight specialists using top-level filename metadata. Use an absolute project path. |
| `activate preview --tier custom --id python-pro --group quality --summary --json` | Select named IDs or groups. Repeat either option to combine them. |
| `activate preview --tier complete --summary --json` | Select all 172 specialists. The four controls have their own lifecycle. |
| `activate apply --token "<token>" --approval "approve:<approval_digest>" --json` | Apply only the exact preview the user approved. |
| `activate cancel --token "<token>" --json` | Cancel a pending activation. |

The default action is `install`. For any tier with specialists, add `--action update` to migrate matching profiles and fill missing members of the selection, or `--action uninstall` to remove recognised files. Choosing a smaller tier leaves other profiles in place.

A preview with changes writes private plan and review files. `--summary` keeps the full per-file content in the review file. Inspect that file and the proposed paths before granting approval. Use only the token and digest from the same unexpired preview. See [setup and approval](onboarding.md) for consent, refusal and recovery.

## Optional terminal setup

To install four control profiles and the complete set of 172 specialists, use a real terminal on macOS, Linux or WSL.

```sh
python3 -m laneorchestrator setup
```

Both input and output must be attached to a TTY. Inspect the combined preview before entering `y` or `yes`. Empty input cancels. Piped and redirected input are refused. The command installs controls first and verifies the final state. For a subset of specialists, use `activate`. If setup reports `SETUP_PARTIAL`, follow [recovery](troubleshooting.md#setup-reports-setup_partial).

```sh
python3 -m laneorchestrator setup --json
```

This read-only inspection returns `SETUP_INTERACTIVE_REQUIRED` on supported systems and provides the interactive command. Native Windows users get WSL guidance.

## Routing v3

The installed skill defaults to [routing v3](routing-v3.md). The local planner returns a decision. The host controls permissions, execution and runtime evidence. Check the decision even when the CLI exits successfully. A blocked task still needs its missing requirement resolved.

| Command fragment | Effect |
| --- | --- |
| `policy --host-models PATH [--mode MODE]` | Inspect supplied host capabilities, supported settings and starting preferences. |
| `orchestrate --v3 --objective TEXT [route options] [--session PATH] [--host-models PATH] [--assignments PATH]` | Prepare a schema-3 assignment card. Missing host evidence prevents delegation. |
| `orchestrate --v3 --brief --objective TEXT [route options] [--json]` | Return a one-line owner decision or `data.summary`. Excludes assignment and discovery inputs. |
| `orchestrate --v3 --brief --require-direct --objective TEXT [route options] [--json]` | Stop before reading source on any non-direct route. Exit 1 and retain the summary. A direct result still needs write authority. |
| `orchestrate --v3 --brief --objective TEXT [route options] --focus TERMS < FILE` | Append [bounded source excerpts](routing-v3.md#read-source-during-a-decision) to human output. For one Python definition substitute `--focus-symbol NAME`. Both options require human brief output and reject JSON and full route cards. |
| `select --card PATH --session PATH --host-models PATH --assignment ID --task ID --request PATH` | Revalidate the card and reserve a launch. Use `owner` for preflight without a launch. |
| `usage status --task ID --json` | Inspect reservations, actual usage, missing counters, retry costs and remaining capacity. |
| `usage status --task ID --brief` | [Check remaining calls, slots and holds](ledger.md#check-capacity-quickly) without printing launch history. Add `--json` for counters. |
| `usage outcome --task ID --card PATH --request PATH --json` | Assess supplied checks, scope, blockers and review against the final diff. |
| `usage estimate --request PATH --json` | [Compare metered and uncached scenarios](ledger.md#estimate-before-dispatch) using your counters and rates. Reads no task ledger. |

Use `--mode auto|economy|quality|fast` for one v3 request. A mode alone leaves both settings locked. Pass only a direct user instruction to `--user-preference`. If that instruction changed a permission, repeat it at selection or supply the same effective permissions through the trusted session. See [operating modes](operating-modes.md).

A worker or reviewer reservation returns `reserved_for_dispatch` on success. The host must dispatch once and report the result. See [the task ledger](ledger.md) for `usage init`, `reserve`, `settle`, `reconcile`, `finish`, `estimate` and `forecast`. The optional [host adapter](host-adapter.md) consumes events through a host-supplied connection.

## Read-only commands

| Command fragment | Purpose |
| --- | --- |
| `version --json` | Report package, manifest and envelope versions. |
| `doctor --json` | Include the original CLI and global control readiness checks. |
| `status [--essential] --json` | Inspect configuration, controls and receipts. The default checks full control readiness. Essential accepts a clean installation with no controls. |
| `voltagent inventory --json`, `voltagent status --json` | Inspect the pinned bundle or its installation state. |
| `catalog --query TEXT [--cwd PATH] [--context TEXT] [--skills-root PATH] [--agents-root PATH] [--no-default-roots] [--top-skills N] [--top-agents N] [--unscoped-high-risk]` | Return bounded capability suggestions. |
| `benchmark --json` | Evaluate the committed routing and capability corpora from a source checkout. |
| `usage --ledger PATH --packet ID --json` | Assess a [host-supplied snapshot](usage-controls.md) without reserving a launch. |
| `policy --json` | Show the configured selection preset and task preferences. |
| `orchestrate --objective TEXT [route options] [--context TEXT] [--agents-root PATH]` | Return a schema-2 scope card pending an Astra decision. Use `--legacy` for schema 1. |
| `select --decision PATH --host-models PATH --task-kind KIND` | Validate a schema-2 selection against host-supported settings. |
| `route --objective TEXT [--known-area] [--acceptance-criteria] [--files N] [--risk-assessment low\|normal\|high\|unknown]` | Return a legacy route decision and role availability. |

Discovery treats metadata as untrusted data. It skips symbolic links and never installs or runs a result. On v3 cards, suggestions remain separate from actual assignments.

## Mutating commands

Use macOS, Linux or WSL for configuration and profile changes. Read the [configuration guide](configuration.md) and [upgrade instructions](upgrading.md) before applying a plan. Each apply requires explicit approval of the corresponding preview. Angle-bracketed values below are placeholders. Replace them before running a command.

| Operation | Preview | Apply after review |
| --- | --- | --- |
| Saved preferences | `configure preview --set ROLE.FIELD=VALUE --json` | `configure apply --token <bound-token> --approval approve:<approval-digest> --json` |
| Four controls | `profiles ACTION preview --json` | `profiles ACTION apply --token <bound-token> --approval approve:<approval-digest> --json` |
| Complete specialist pack | `voltagent ACTION preview --json` | `voltagent ACTION apply --token <bound-token> --approval approve:<approval-digest> --json` |

Use `install`, `update` or `uninstall` for `ACTION`. Controls also support `adopt` for exact historical files. For selected specialists, use [optional activation](#optional-specialist-activation). Preserve edited files and request a fresh preview after a conflict. See [removal](removal.md) for retained state.

For a fresh specialist-only installation of all 172 profiles, run the preview and review its full contents.

```sh
python3 -m laneorchestrator voltagent install preview --json
```

After approval, substitute the values from that exact preview.

```sh
python3 -m laneorchestrator voltagent install apply --token <bound-token> --approval approve:<approval-digest> --json
```

## Schema-2 compatibility

For integrations using schema 2, call the module without `--v3`.

```sh
python3 -m laneorchestrator orchestrate --objective "<task>" --json
```

Integrations must set `--read-only-task` for diagnosis or review without implementation. Never infer permission to edit from the wording of a request or a route card. Use `--require-independent-review` for consequences confirmed through inspection or a user review requirement. `--change-scope editorial` requires an inspected, non-operational wording change with low risk, known scope, acceptance criteria and a recognisable editorial target. Risk signals remain visible. See the [selection policy](../skills/laneorchestrator/references/routing-policy.md).

`select --decision <decision.json> --host-models <host-models.json> --task-kind routine --json` validates Astra's decision. The decision file contains `model`, `reasoning_effort` and `reason`. The host file maps model IDs to supported thinking levels. Use bounded, regular, non-symlink JSON files. The invoking host must verify the origin and freshness of its evidence.

Task kinds are `investigation`, `small`, `routine`, `demanding` and `review`. Supported schema-2 presets are `astra-adaptive`, `all-astra` and `manual`. Supply `--user-override` only for an explicit user choice. `validated_for_dispatch` indicates that the selection passed validation. The [host still has to launch the agent](../skills/laneorchestrator/references/dispatch.md).

## Legacy compatibility example

This example returns the original fixed-lane routing payload.

```sh
python3 -m laneorchestrator route --json --objective "Fix a README typo" --known-area --acceptance-criteria --files 1 --risk-assessment low
```
