# Usage controls

## Which interface to use

For a v0.6.4 task with delegation, a tracked budget or required review, use [routing v3](routing-v3.md) and one [task ledger](ledger.md). A short owner decision can cover bounded work without a ledger. It provides no reservation.

Use `select --card` for a planned assignment. It reserves a worker or reviewer launch before returning settings. For tracked owner edits, run the owner preflight first. Preserve the same task ID, limits and review holds across corrections. Reconcile uncertain launches against host evidence before retrying.

When the question is simply whether two jobs fit, compare free child slots with available calls after holds. A predicted finish time never frees a slot. See [compact status](ledger.md#check-capacity-quickly) for the current task.

If you control the entire task and receive exclusive counters, [include the coordinator](ledger.md#include-the-coordinator) from the first turn. Otherwise report recorded launches only. A direct edit with no recorded calls has unknown total usage.

The ledger defaults to eight controlled calls, two concurrent children and one retry per assignment. Failures and cancellations consume calls. Use [the task report](ledger.md#read-the-task-report) to inspect per-agent usage, missing counters and retry costs. An estimate is separate from final measured usage. A missing counter remains unknown.

The optional [host adapter](host-adapter.md) reads events from a connection supplied by the caller. A running call can exceed its estimate. A hard cap requires host enforcement. The ledger covers only the launches it records and cannot establish account-wide spending.

## Read-only snapshot checker

The following instructions apply to `usage --ledger PATH --packet ID`, the compatibility interface for a host that manages its own reservations.

Before dispatch, choose a call budget appropriate to the task. A small change may
need no delegated agents. The usage checker defaults to eight calls total and at
most two retries per packet. User limits take precedence within that retry ceiling.

The host records one entry per launch in a temporary ledger. Reserve a `pending`
entry before launching, then update that entry to `completed` or `failed`. Count
coordinator and reviewer calls as well as implementations. Use distinct packet IDs
only for distinct work. Renaming a retry cannot reset its limit. Keep the ledger outside the product
repository unless the user asks to retain it.

```json
{"schema_version":1,"calls":[{"id":"launch-1","packet":"bug-fix","agent":"python-worker","status":"completed","usage":{"input_tokens":1000,"output_tokens":200,"cached_input_tokens":500}}]}
```

Invoke the module's `usage` command with `--ledger <path>`,
`--packet <next-packet>`, optional `--max-calls`, `--max-retries`, `--max-tokens`,
and `--json`. A blocked launch returns exit 1 with `USAGE_LIMIT` and stop reasons.
The response includes per-packet, per-agent and total observed counters. Null usage means
unknown. A configured token ceiling blocks subsequent launches when
any call has unknown usage. Cached input is already part of input tokens and is
not added again. Convert cumulative session totals to incremental per-call counters.

The checker reads a host-supplied snapshot. The host must serialise checking and
reserving a launch so concurrent workers cannot spend the same budget. This
command does not launch agents, enforce a server-side token cap, or cancel work.
One running call can exceed the observed-token threshold before it reports usage.
Use provider output limits and timeouts when supported. It does not estimate
money or infer account-wide usage from local counters.

On exhaustion, return completed work, known usage, unknown counters and the next
unfinished packet. Continue only after the user changes the budget. Do not
silently restart a ledger or switch models to bypass a stop.
