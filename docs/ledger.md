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
For owner edits on a routing card, use the card-bound
[`select --assignment owner` preflight](routing-v3.md) to bind those checks to the work.
Check `data.allowed` and confirm `data.remaining_holds.review.calls` equals 1 when
review is required. A first successful reservation can also initialise the
policy. A required reviewer cannot create its own hold at launch time.
Later requests may omit the limits and holds or repeat them unchanged.
When an investigation uncovers consequential work, use owner preflight on a
fresh card to add a one-call review hold to the same task. Finish running
assignments first. Keep all existing holds and limits unchanged. This addition
is available before verification or review starts and only if the remaining
budget covers it. A rejected request does not create a hold. Looking up an
unknown task with `status` leaves the filesystem unchanged.
The ledger also remembers the lowest admitted host `launch_limit` for the task,
including across refreshed cards, retries and separate verification calls.
Do not restart a task, change an assignment ID or open another ledger to bypass
a stop. A higher limit requires revised authority outside this interface.

## Include the coordinator

By default, `accounting_scope` is `controlled_launches`. A preflight can approve
a direct edit without launching anything. Zero launches says nothing about the
cost of the owner's time in Codex. The host can account for this work when it
controls the task from the start and can isolate the owner's usage.

1. Set `"require_coordinator": true` inside the initial `limits`. This choice
   is fixed. Older ledgers retain their original scope.
2. Reserve the actual owner turn with stage `coordinator` before it starts.
   Include its requested settings and an estimate for each capped resource.
   It consumes one call and leaves child slots free. This records existing
   work. Never start a second agent to fill this role.
3. Keep the coordinator active during the owner preflight, implementation
   and child checks. Settle each child first. Settle the coordinator with
   its own exclusive counters, excluding all child usage. Use separate
   reservations and repeat the owner preflight for new turns. Keep the
   same assignment for a retry.
4. Inspect `usage outcome`. The field `recorded_final` covers recorded calls.
   With coordinator tracking, `workflow_usage` gives measured tokens,
   microcredits and elapsed milliseconds from first reservation to last
   settlement. A missing or overlapping count remains null. Untracked,
   interrupted or unfinished coverage cannot establish a workflow total.

If the coordinator finishes before a child, keep all receipts and reconcile
the child. A new coordinator must take over before completion. Recheck the
owner's scope before more edits and reopen checks after corrections. The
`coordinator_gap` flag preserves the interruption and the workflow totals
stay null even after recovery. The host remains responsible for reporting
every turn and any time beyond this span. This is admission control. A
running call may exceed its estimate.

## Check capacity quickly

For an existing task, use `usage status --task example-01 --brief` to see
remaining calls and budget, active work, free child slots, deadlines and
outstanding checks. The same read works in a script.

```sh
python3 -m laneorchestrator usage status --task example-01 --brief --json
```

Right after the example above, two of four calls remain available for work.
Verification and review each hold one call. Both child slots are free.
An active coordinator consumes a call and leaves the child slots unchanged.
An active check can block new work even when a slot is free. Local verification
can be required with zero calls held.

- `available` subtracts recorded spend, reservations and remaining holds.
  A null balance means no cap unless the resource appears in `capped`, in
  which case usage evidence is incomplete. A negative balance is a shortfall.
  An `_over_budget` warning remains visible even if the final total is unknown.
- `final` uses complete exclusive measurements only. Cached input and reasoning
  are breakdowns. Never add them to the total. `counted_output_tokens` includes
  separately reported reasoning when required by the host.
- `issues` counts warnings. After an interruption, mismatch or missing counter,
  use the [full report](#read-the-task-report) to find the exact launch to
  reconcile. The short view omits identifiers and per-agent records.

If the first policy was refused, the short view reports that no policy was
admitted. Use full status to inspect the failed setup. A hold with zero calls
does not prove a check passed.

This snapshot grants no permission and reserves nothing. The host still
checks ownership, isolation and current limits at selection. For a hypothetical
question, work from the stated limits and flag missing facts. Do not open
a new ledger or start a worker to see if it fits.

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
  Each delegated verification or review hold covers one task obligation.
  Renaming that assignment does not reset its retry limit.
- Supply a positive estimate for every capped resource. Use an explicit
  allowance or the forecast below. The ledger subtracts observed spend,
  unused reservations and outstanding holds before admitting more work.
  A check converts its hold to an active reservation. Workers and checks
  cannot race each other. A failed check restores its hold. A later worker
  requires fresh checks. Owner edits cannot overlap a running verification
  or review. Before editing again after either check has completed, use
  `reopen_checks: true` in a new preflight. This keeps spending and retry counts,
  invalidates prior approval and restores the holds only when they still fit.
  If a held check has no attempts left, `verification_retry_limit` or
  `review_retry_limit` blocks rework. A delegated hold needs at least one
  concurrent slot, even when the owner will do all implementation work.
  A held verification launch must complete successfully
  before review. For local verification without a launch, reserve `calls: 0`
  and attest `"verification_complete": true` on the review reservation.
- With a Unix millisecond `limits.deadline_ms`, each admission requires
  `critical_path_ms` covering the longest remaining path through integration
  and review. With `limits.hard_cap_required`, each admission requires
  `hard_cap_confirmed: true` from a host that can enforce an in-flight limit.
  Local projections can overshoot when the host reports higher actual usage.

### Concurrent work and review

Use one ledger per task. Two active assignments must share the same approved parallel plan. A new decision cannot turn independent reservations into an unchecked pair. Follow these stops before requesting another launch.

| Stop | Next action |
| --- | --- |
| `coordinator_required` | Reserve the current coordinator before its work. A previous or unresolved call cannot cover a new turn. |
| `coordinator_ended_early` | Reconcile children and resume with a funded coordinator. Preserve the earlier call and its usage. |
| `coordinator_settings_conflict` or `coordinator_scope_conflict` | Stop. Match the current owner settings, original card and host evidence. A new timestamp is acceptable after admission if the scope stays identical. |
| `worker_active` or `worker_scope_conflict` | Wait for the current worker or reconcile an interruption. Check ownership and isolation before the next wave. |
| `owner_scope_conflict` | Confirm that the owner and worker are using the same assessed scope and permissions. Recheck the owner after the previous wave finishes. |
| `implementation_outstanding` | Finish and settle all planned workers, integrate the edits and verify the current diff before review. |
| `review_scope_required` | Reserve the reviewer with `select --assignment review` against the approved card. A standalone `usage reserve` cannot stand in for a card-bound review. |

Standalone ledger clients can account for launches without cards. They do not receive host dispatch authority from the ledger. For an implementation with only read-only advisers, the owner must still pass preflight before editing. A reviewer cannot approve stale work after corrections.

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
supplies an exclusive snapshot. Once supplied, exclusive counters cannot be
replaced by an aggregate marker or decreased. During a running launch, omit
`usage` for a settings-only update. Explicit `"usage": null` reports a gap.
The ledger preserves the last known counts and pauses new capped work until
fresh evidence arrives. A partial snapshot blocks each capped resource whose
total is unknown. Missing final usage also blocks closure for that resource.

## Read the task report

Use `usage status --task example-01 --json` to inspect `data.accounting`.
The same report is returned by `usage finish` before any approved cleanup.
It covers only launches recorded for this task. The owner's other turns and
account-wide charges are outside its scope. A successful status read grants
no launch permission.

| Field | How to read it |
| --- | --- |
| `task`, `by_stage`, `by_agent` | Three views of the same launches. Each includes call counts, statuses, retries and elapsed time. A null agent means the host supplied no identifier. |
| `retry_usage` | The subset spent on repeat attempts, already included in the task totals. Null when there were no retries. |
| `estimated` | Sum of the original per-launch allowances when every launch in that group supplied an estimate. Holds are separate. |
| `known_subtotal` | Available exclusive measurements, including partial and running reports. A null value means there is no measurement for that resource. |
| `final`, `counters` | A total appears only when every launch in the group has final evidence for that resource or counter. Zero requires an explicit measurement. |
| `estimate_coverage`, `final_coverage` | Number of launches with the relevant evidence. Compare each count to `calls`. |
| `attempts` | Look up a launch ID for its attempt number, elapsed time, issues and mismatch sources. The first attempt is 1. |
| `mismatches`, `runtime_unconfirmed` | Counts of launches with conflicting settings or missing runtime evidence, respectively. A launch may count in both. |
| `over_budget`, `deadline_remaining_ms` | Resources already above their caps and time until the deadline. A negative time means the deadline has passed. |
| `shortfall`, `hold_blockers` | Known deficits after reservations and holds, plus any check that lacks a slot or has exhausted its attempts. A failed check can leave too little for a retry even before measured spend reaches the cap. |

Use `final.tokens` for comparisons. The individual `counters` retain the
host's reporting conventions, so adding them can double count cached input
or reasoning. In the example above, the worker used 11,800 of the 20,000
tokens reserved. The host reported 1,750,000 microcredits. If it omits the
microcredit counter, `task.final.microcredits` is null even though the
allowance was 2,000,000. The ledger never infers a provider bill from rates.

Elapsed time spans the first reservation to the last finish in each group,
or to the current local time while active. It includes gaps. Parallel work
overlaps, so adding the groups' times would overstate wall time.
For an active launch, `last_update_age_ms` measures time since its last
recorded change. Age alone never releases a reservation. For `confirm_dispatch`
or `unresolved_launch`, check the original launch ID with the host before
reconciling. For `exclusive_usage_required` or `usage_gap`, recover the
launch-specific measurements. For `settings_mismatch`, inspect the requested,
accepted and observed settings and pause dependent work.

Inspect `data.stop_reasons`, `available`, `observed`, `reserved`, `remaining_holds`,
`unknown` and `counter_coverage` for admission details. The original `observed`
and `totals` fields are numeric subtotals and can be zero when evidence is
missing. A cached input or reasoning count on its own establishes a lower
bound. The ledger flags a proven overrun even when the full total is unknown.
It adds reasoning to output only when the host reports them separately.
Use `accounting.task.final` for complete measurements. Check `launches`
for original assignments, settings and local receipt timestamps in milliseconds.
A completed launch alone does not establish acceptance or independent review.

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

To limit history by age, add `max_age_ms` to the `usage forecast` request or
pass it as a Python keyword argument. Give each observation an `observed_ms`
Unix timestamp in milliseconds. For example, `max_age_ms` of 86400000 accepts
the previous 24 hours, including the exact boundary. Inspect `excluded` for
rows outside the comparison group, future timestamps, stale entries and
undated entries. Without an age limit, undated history remains eligible.
Future dates are always excluded. The 20-row minimum applies after filtering.
Observation IDs must be unique across the entire supplied history.

`estimate_microcredits(usage, rates)` accepts `fresh`, `cached` and `output`
credits per million tokens as integers or decimal strings. Supply rates for
the actual model, date, provider, plan and tier. The helper rounds up to a
whole microcredit. Keep forecasts separate from observed provider charges.

To see how much an estimate depends on cached input, save a snapshot like
this as `estimate.json`. These sample rates are illustrative.

```json
{"usage":{"input_tokens":1000,"cached_input_tokens":950,"output_tokens":10},"rates":{"fresh":200,"cached":10,"output":1000}}
```

Run `python3 -m laneorchestrator usage estimate --request estimate.json --json`
from the plugin root. Python hosts can call `estimate_usage(usage, rates)`.
The result reports 1,010 total tokens, 50 uncached input tokens and 10
counted output tokens. The estimate is 29,500 microcredits. At the same
volume with no cache hits, it would be 210,000 microcredits. A repeat with
half the input and no cache hits would cost 110,000 microcredits at these
rates. A shorter request can still cost more.

If the cache count is missing, `estimated_microcredits` stays null.
`no_cache_microcredits` still shows the fixed-volume scenario when input and
output are known. Neither value predicts the next cache hit, changes a
reservation, measures a weekly allowance or records an actual charge.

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
