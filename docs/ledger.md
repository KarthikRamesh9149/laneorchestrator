# Transactional usage ledger

Use one task ID across coordinators, workers, retries, verification and review.
The integrated host must commit a reservation **before** each launch and honour
a refusal. The ledger runs locally and makes no provider calls. For the legacy
read-only assessment, see [Usage controls](usage-controls.md).

## Start a task

Put the following example in a private `init.json` file. The numbers illustrate
a four-call budget with one verification and one independent review held back.
One credit equals 1,000,000 microcredits.

```json
{
  "limits": {
    "max_calls": 4,
    "max_concurrent": 2,
    "max_retries": 1,
    "max_tokens": 50000,
    "max_microcredits": 5000000
  },
  "review_required": true,
  "holds": {
    "verification": {"calls": 1, "tokens": 5000, "microcredits": 500000},
    "review": {"calls": 1, "tokens": 10000, "microcredits": 1000000}
  }
}
```

```sh
python3 -m laneorchestrator usage init --task example-01 --request init.json --json
python3 -m laneorchestrator usage status --task example-01 --json
```

`init` checks the budget and freezes the policy without consuming a launch.
Use it before a consequential change by the existing owner. Check
`data.allowed` and confirm `data.remaining_holds.review.calls` equals 1 when
review is required. A first successful reservation can also initialise the
policy. A required reviewer cannot create its own hold at launch time.
Later requests may omit the limits and holds or repeat them unchanged.
When an investigation uncovers consequential work, use owner preflight on a
fresh card to add a one-call review hold to the same task. Finish running
assignments first. Keep all existing holds and limits unchanged. This addition
is available before verification or review starts and only if the remaining
budget covers it. A rejected request does not create a hold.
The ledger also remembers the lowest admitted host `launch_limit` for the task,
including across refreshed cards, retries and separate verification calls.
Do not restart a task, change an assignment ID or open another ledger to bypass
a stop. A higher limit requires revised authority outside this interface.

## Reserve a launch

Save this example as `reserve.json`. Use the host's real settings and digests
when binding a reservation to a selection. The example digests are placeholders.

```json
{
  "launch_id": "attempt-01",
  "assignment": "api",
  "stage": "worker",
  "agent": "python-pro",
  "requested": {"model": "gpt-6.3-astra", "effort": "high"},
  "card_id": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "host_fingerprint": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "review_required": true,
  "estimate": {"tokens": 20000, "microcredits": 2000000}
}
```

```sh
python3 -m laneorchestrator usage reserve --task example-01 --request reserve.json --json
```

A successful reservation is durable before the command returns. Dispatch once.
Duplicate IDs refuse dispatch. If a response is lost, inspect status and match
the launch ID against host evidence. `status` alone never authorises dispatch.

- Use stages `coordinator`, `worker`, `verification` and `review`. Optional
  `parent` names an active controlled coordinator. Only one level of delegation
  is supported. Optional `agent` identifies the assigned specialist.
- Use short opaque identifiers, at most 80 ASCII letters, digits, dots, hyphens
  or underscores. Keep the same `assignment` for each attempt at one packet.
  `card_id`, `host_fingerprint`, `assignment_digest` and the review-only `diff_id` are optional
  lowercase SHA-256 digests. The host must validate the underlying evidence.
- Defaults allow eight controlled launches, two concurrent children and one
  retry per assignment. Lower limits, including zero, apply. A second retry
  requires `max_retries` of 2, a short `retry_reason` code and available funds.
  Failed and cancelled attempts consume a call. A retry gets a new launch ID.
- Supply a positive estimate for every capped resource. Use an explicit
  allowance or the forecast below. The ledger subtracts observed spend,
  unused reservations and outstanding holds before admitting more work.
  A check converts its hold to an active reservation. Workers and checks
  cannot race each other. A failed check restores its hold. A later worker
  requires fresh checks. Owner edits cannot overlap a running verification
  or review. Before editing again after either check has completed, use
  `reopen_checks: true` in a new preflight. This keeps spending and retry counts,
  invalidates prior approval and restores the holds only when they still fit.
  If there is no reviewer attempt left, `review_retry_limit` blocks rework.
  A held verification launch must complete successfully
  before review. For local verification without a launch, reserve `calls: 0`
  and attest `"verification_complete": true` on the review reservation.
- With a Unix millisecond `limits.deadline_ms`, each admission requires
  `critical_path_ms` covering the longest remaining path through integration
  and review. With `limits.hard_cap_required`, each admission requires
  `hard_cap_confirmed: true` from a host that can enforce an in-flight limit.
  Local projections can overshoot when the host reports higher actual usage.

## Record evidence and recover

Save a launch-specific snapshot in `event.json`. Counters are cumulative
**within this launch**. Convert cumulative thread counters to deltas from
a known baseline before updating the snapshot. Supply null for missing evidence.

```json
{
  "launch_id": "attempt-01",
  "status": "completed",
  "accepted": {"model": "gpt-6.3-astra", "effort": "high"},
  "observed": null,
  "usage": {
    "input_tokens": 10500,
    "cached_input_tokens": 8800,
    "output_tokens": 1300,
    "reasoning_tokens": 300,
    "reasoning_included": true,
    "microcredits": 1750000,
    "tool_ms": 1200
  }
}
```

```sh
python3 -m laneorchestrator usage settle --task example-01 --request event.json --json
```

`settle` accepts `completed`, `failed` or `cancelled`. Use `usage reconcile`
with the same flags for additional terminal evidence, a `running` update or
an `unresolved` launch after a missing acknowledgement. Confirm cancellation
with the host before recording it. Unresolved launches retain capacity and
block new work. Replaying a snapshot does not add another charge.
Terminal states cannot change. A known model or effort mismatch, or a host
`mismatch: true` event, pauses new work even if a later event reports a match.

Cached input is a subset of input. Output includes reasoning by default.
Set `reasoning_included` to false for disjoint counters or null when ambiguous.
An inclusive parent report uses top-level `aggregate: true`. Its raw counters
stay on the launch and are excluded from attributed totals until the host
supplies an exclusive snapshot. Even while the parent is running, new capped
work must wait for complete exclusive counters for the capped resources.
Missing final usage blocks admission for the affected capped resource.
Never treat unknown usage as zero.

Inspect `data.stop_reasons`, `available`, `observed`, `reserved`, `remaining_holds`,
`unknown` and `counter_coverage`. Check `launches` for individual assignments,
settings and local receipt timestamps in milliseconds. `elapsed_ms` measures
wall time from the first reservation. A completed launch alone does not establish
that the work passed acceptance or independent review.

`usage outcome` requires an admitted policy. For direct editing, an
owner assignment or mandatory review, run card-bound `select --assignment owner`
before editing. The ledger binds the preflight to that scope. An earlier
investigation, a different assignment or a denied recheck cannot authorise
the new work. Check `owner_preflight_missing` if acceptance is blocked.
A refused first preflight leaves
`policy_admitted` false and cannot count as an accepted task. If an in-flight
call exceeds a token or microcredit limit, the outcome is `blocked` and
`over_budget` names each exceeded limit. Actual usage is retained. Missing
counters appear under `unknown`. An investigation can conclude with findings
only, even if a specialist took the assignment.

## Estimate before dispatch

Python hosts can use `laneorchestrator.usage.forecast(group, observations)`.
Match `task_type`, `scope`, `role`, `model`, `effort`, `host_version`,
`service_tier` and `context_size` exactly. Each row has a unique `id`, `group`,
`status` of completed or failed, `tokens` and `microcredits`. The nearest-rank
90th percentile is available per resource with at least 20 comparable rows
and complete coverage. Inspect the returned `coverage` and supply its
`estimate` to the reservation. With sparse history choose a defensible allowance
or stay with the current owner.

`estimate_microcredits(usage, rates)` accepts `fresh`, `cached` and `output`
credits per million tokens as integers or decimal strings. Supply rates for
the actual model, date, provider, plan and tier. The helper rounds up to a
whole microcredit. Keep forecasts separate from observed provider charges.

## Close and protect the task

After confirming completion, pass a private file containing
`{"complete": true}` to `usage finish --task example-01 --request finish.json --json`.
The host may attest local zero-call verification with `"verification_complete": true`.
Active calls, mismatches, outstanding checks and missing capped counters prevent
closure. Successful closure removes the database by default. Add `"retain": true`
only with approval to keep a closed ledger. A later explicit finish without
retention removes it. Never reuse a completed task ID.

The Python entry point is `laneorchestrator.ledger.operate(state_root, task, operation, request)`.
The CLI stores a per-task SQLite database under
`$CODEX_HOME/laneorchestrator/ledgers` on supported POSIX hosts. It validates
private directories (0700), single-owner files (0600), links and file identity,
and serialises operations with a directory lock and SQLite transactions.
Use trusted local storage and opaque IDs. Keep private request files outside
the repository. Exclude personal data, prompts, paths, logs and credentials.
The host owns request-file cleanup and must call finish at task completion.
