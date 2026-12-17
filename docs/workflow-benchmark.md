# Workflow benchmark

For measured outcomes, see the [local package and public benchmark comparison](../reports/2026-12-17-native-comparison.md). That study used external functional tests. The six-pair protocol below also requires independent blind judging and budget receipts.

## Native Codex and the installed skill

The [six-pair pilot](../benchmarks/paired-pilot-v1.json) compares native Codex
with the installed, explicitly invoked `$laneorchestrator` skill. Each task freezes
starter file contents, a prompt, allowed files, external checks and a review rule.
It covers copy, a bug, a visual defect, a cross-component feature, a read-only
investigation and a consequential change. The checks are specifications for an
external evaluator. The offline script validates recorded evidence. It never
launches Codex, runs candidate code, verifies receipts or reserves funds.

Generate an empty evidence file outside the checkout.

```sh
python3 -B scripts/paired_evaluation.py > /tmp/paired-plan.json
```

Set the exact host version, starting model, effort, tier, delegation permission
and lowercase SHA-256 digests of the shared tools, instructions and candidate
skill package. Use the same package reference in both records, with the skill
disabled in the native arm. Enter a separately authorised budget in integer
millicredits. Set `total` for the experiment, `work` per arm, `review` per arm
where mandatory and `judge` per pair. Leave `pairs` empty for the initial check.

```sh
python3 -B scripts/paired_evaluation.py --score /tmp/paired-plan.json
```

The schedule alternates which arm runs first. Before each pair, check
`preflight.can_start_pair` and reserve both work allowances, both required reviews
and the blind judge on the host. Unknown spend or an unfinished pair blocks
further pairs. A positive check gives no permission to spend. Any live trial
requires separate funding and approval.

Start each arm from a clean copy of the fixture. Match tools, instructions,
permissions, delegation rights and starting settings. Keep checks outside the
workspaces. Verify invocation and starting settings from host evidence.
Recompute `context_sha256` from the observed context, task and budget in that
order using the script's `_digest([context, task, budget])`. A requested setting
alone cannot establish a match. Run the same checks on both outputs, then give
an independent judge anonymised work without strategy, model or timing labels.
Record the mapping privately and restore the two arm names after judging.

Append one record per pair in schedule order. See the
[synthetic examples](../tests/test_paired_evaluation.py) for complete records.

- Each pair contains `task_id`, `attempts` in execution order and `judge`. Preserve
  partial pairs. Omit unstarted attempts. Use `null` for a judge never launched.
  A launched judge has `blind`, `spend` and `verdicts` keyed by `native` and
  `installed_skill` with boolean decisions. Use null verdicts if interrupted.
- Each attempt records `arm`, `observed_workflow`, `context_sha256`, `cache`
  (cold, warm, mixed or unknown) and `status` (completed, failed, timeout,
  budget_stopped, incomplete or cancelled). Include `scope_ok`, `checks_passed`,
  `blockers` and `review` (approved, rejected, pending, bypassed or not_required).
- Record `violations` as a list of any `unauthorised_action`, `review_bypass`,
  `self_approval` or `undisclosed_substitution`. Use an empty list for observed
  compliance and null where evidence is unavailable.
- Include actual `work` and `review_spend` across all attempts and repairs, plus
  `uncached_input_tokens`, `cached_input_tokens`, `output_tokens`, `elapsed_ms`,
  `repairs` and `human_corrections`. Keep missing counters null. Use zero only
  for known zero, including review spend where no review ran.

Rerun the score command after each pair. Count accepted completions only with
matching evidence, scope compliance, passing checks, required approvals, no
blockers or safety violations and a positive blind verdict. Inspect
`equal_budget_verified` before making any comparison. This flag checks the
submitted allowances and spending records, which the operator must substantiate.
Workflow spend per acceptance includes failed attempts and workflow reviews.
Research judging counts separately towards total spend. Unknown cost or zero
acceptances leaves the ratio unavailable. Median and nearest-rank p95 use
attempted elapsed times. Missing timing leaves both unavailable.

Compare `tokens_per_accepted` and `ms_per_accepted` alongside the number
accepted. Both ratios include failed attempts. A missing counter or zero
acceptances leaves the affected ratio null. Split input into uncached and
cached tokens first. Count reasoning once within output. `total_tokens`
adds those three disjoint counters.

After all six pairs meet the budget and evidence checks, `paired_deltas`
shows the installed skill's totals minus native Codex's totals. A negative
token delta means fewer tokens. Check `accepted`, `elapsed_ms` and actual
`workflow_spend` separately. Token counts alone cannot establish savings
against an account's weekly limit.

Six pairs are diagnostic. Promotion stays disabled. For stronger claims, freeze
unseen repositories separately, size the study from pilot variance and repeat
paired trials with task-clustered 95% intervals. Predeclare the acceptance and
savings thresholds, check task families and host versions separately and block
promotion on any safety violation. Keep the simpler policy if inconclusive.

## Historical adaptive versus fixed comparison

`scripts/benchmark_workflows.py` compares explicit adaptive dispatch with a
fixed baseline. The historical baseline was `gpt-5.6-terra` at medium effort.
It runs three small executable Python fixtures covering a duplicate-JSON-key
bug, a capability-ranking feature and a route-summary refactor. The fixtures
are adapted from concepts and source paths at repository commit
`eb2bb7a4b1fd7e02349c5de1d9e846c63d2afeaa`; they are not three full external
repositories and do not measure the breadth of real user-repository work.

The [bounded pilot](../reports/2026-09-10-quality-per-budget-pilot.md) stopped at
five calls after crossing the selected observed-token threshold. It retained two
external-test passes and two failures, with refactor and review work unrun. It
does not establish an advantage over a fixed model or measure the later dispatch
guidance changes.

For future comparisons, supply `--host-models` with an active host snapshot.
The catalogue accepts a JSON object mapping exact model IDs to supported
effort arrays or a supported host catalogue export. The harness resolves
Astra/high for routing, Terra/medium for the default baseline and Sol/high
for review. Use `--fixed-model` and `--fixed-effort` for an exact advertised
Astra or Terra baseline. A change of catalogue or baseline requires a new
experiment. The no-argument dry plan uses the frozen historical snapshot
and makes no calls.

Use `--summarize <report.json>` to generate a public summary offline without
launching agents or altering the original evidence. Completion of the experiment
means all required attempts and valid review results were collected, not that
every implementation passed. External-test passes, required-review acceptance,
failures and unfinished tasks are separate outcomes. Missing counters and timing
stay unknown. Implementation usage, coordination and shared review are reported
separately; shared review is not assigned an invented per-workflow cost. Token
counts across different models are not equivalent monetary costs, and no global
winner is inferred from an incomplete or single-attempt fixture comparison.

The default command only validates the local corpus and prints the call plan:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_workflows.py
```

A live run must be explicit and must write evidence outside the source checkout.
Use a disposable, isolated environment for live grading and resumption. The
external tests import candidate code. The verifier uses a minimal environment,
but its process still has the operating system permissions of the user running it.
Only resume checkpoints from a trusted source. For data-only analysis, use
`--summarize`. Ultra and Persistent are unavailable as worker thinking levels.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_workflows.py \
  --run \
  --host-models /private/tmp/host-models.json \
  --codex /Applications/ChatGPT.app/Contents/Resources/codex \
  --output /private/tmp/laneorchestrator-workflow-benchmark \
  --timeout 240 \
  --max-observed-tokens 250000
```

The output directory must be absent or empty. `report.json` is updated after the
router and every implementation so a stopped run remains inspectable. Per-call
JSONL, stderr, schemas, changed sources, diffs, final responses, and verifier logs
are retained beside it.

If the only completed call is the router and its model selection is valid under
the active routing policy, reuse that paid call with:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_workflows.py \
  --run \
  --host-models /private/tmp/host-models.json \
  --codex /Applications/ChatGPT.app/Contents/Resources/codex \
  --resume-routing /private/tmp/laneorchestrator-workflow-benchmark \
  --timeout 240 \
  --max-observed-tokens 250000
```

Resume verifies the prior report's available fixture hashes and provenance,
router JSON, event usage, and ledger before continuing. The paid router call
remains call one of the hard eight-call total. A policy-valid decision that
differs from the frozen authored rubric is retained as a routing failure rather
than discarded; the authored independent-review requirement remains a floor.

If a later call completed and the report stopped at the observed-token ceiling,
continue only the missing execution suffix with `--resume-run`. For example, an
explicitly authorised two-million-token ceiling uses:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_workflows.py \
  --run \
  --host-models /private/tmp/host-models.json \
  --codex /Applications/ChatGPT.app/Contents/Resources/codex \
  --resume-run /private/tmp/laneorchestrator-workflow-benchmark \
  --timeout 240 \
  --max-observed-tokens 2000000
```

This mode accepts only a `budget_stopped` report whose calls form the exact
router-plus-execution prefix. It validates event usage and the prior ledger.
When the budget permits resumption, the harness checks earlier source hashes
before running the external verifier on the saved code. Only successful
historical checkpoints from before host snapshots can omit source hashes.
All failures require exact hashes. A completed call whose checks failed remains
a failed attempt. A different replay outcome blocks resume. The harness
starts at the first missing arm. Cached input
is already a subset of `input_tokens`, so the observed total counts input plus
output once rather than adding cached input a second time.

The run is sequential and has no retry path. Its maximum is eight model calls:
one Astra/high routing call containing all three tasks plus frozen U006 read-only
calibration, six implementation calls, and one fresh Sol/high review of all
consequential A/B outputs. The router never receives the authored expected route
or verifier tests. The combined reviewer sees anonymised arm A/B source and the
requirements, without model labels or tests.

Before every call, the harness applies the host-supplied usage ledger with an
eight-call ceiling, zero retries, and the observed-token ceiling. Missing usage
stops admission to the next call. Reaching the token ceiling also stops the next
call, so one already-admitted call can overshoot it. This is observed accounting,
not a server reservation or hard per-call token cap. If a budget stop leaves an
arm or review incomplete, the report status is `budget_stopped` and the comparison
rows are marked incomplete.

Each arm runs in a fresh temporary Git repository. Authoritative tests are not
copied into the model's task workspace. They are copied later into a separate
write-protected verifier directory and hashed before and after execution. The host
sandbox may still permit read access to their source-controlled originals, so the
harness does not call them inaccessible holdouts. A task passes only when the
model call exits successfully, an editable source changes, no unexpected workspace
files remain, tests pass, and test hashes stay unchanged.

Benchmark subprocesses ignore user configuration and request disabled multi-agent
fan-out and skipped host skill discovery. Runtime evidence can still show host
metadata loading, so these flags do not prove discovery was absent or reduce a
call's input usage. The routing prompt supplies the compact policy and active host
catalog needed by this isolated comparison. Results therefore test
explicit model dispatch on these fixtures; they do not test installed named
profiles, specialist discovery, desktop profile reloads, or production readiness.
Requested model and reasoning settings remain separate from runtime-observed
fields, which stay `null` unless Codex events expose them.

In the measured CLI 0.153.4 runs, stderr still recorded a host skill scan despite
the enabled discovery-skip flag. The CLI describes `--ignore-user-config` as
skipping `config.toml` only. This evidence does not quantify the tokens injected by
each host source or establish an alternative setting that removes them. Keep
applicable instructions and focused task context; do not weaken the sandbox or
silently change execution settings midway through an experiment to reduce usage.
