# H Economy worker comparison

**Native passed 8/8 functional checks and 8/8 strict checks. Lane passed 8/8 functional checks and 7/8 strict checks.** The study registered eight new paired tasks. 16 of 16 teams ran, with 32 coordinator and worker records.

Across 8 complete pairs, Lane’s combined process time was 4.77% lower, its token count was 8.60% higher and its Standard-rate credit equivalent was 45.71% lower. Actual charges were unavailable.

## Outcomes

| Task | First | Native | Lane | Lane worker | Native / Lane process (s) | Native / Lane equivalent |
| --- | --- | --- | --- | --- | ---: | ---: |
| Spreadsheet column headings | Native | Pass | Pass | Terra medium | 53.8 / 49.2 | 10.701 / 6.128 |
| Wayfinding arrow substitutions | Lane | Pass | Grade only | Luna high | 52.5 / 59.5 | 10.475 / 5.775 |
| Switch debouncing | Lane | Pass | Pass | Terra medium | 61.8 / 50.8 | 11.063 / 3.598 |
| Group shuttle loads | Native | Pass | Pass | Terra medium | 54.0 / 46.1 | 10.540 / 6.448 |
| Seating chart rotation | Lane | Pass | Pass | Terra medium | 59.6 / 57.1 | 11.012 / 6.588 |
| Display unit captions | Native | Pass | Pass | Luna high | 53.9 / 56.2 | 10.278 / 5.479 |
| Equipment size matching | Native | Pass | Pass | Terra medium | 62.7 / 62.6 | 11.315 / 6.319 |
| Outline section numbering | Lane | Pass | Pass | Terra medium | 55.5 / 50.6 | 11.006 / 6.562 |

A pass requires both the independent grade and the full workflow. “Grade only” means the implementation passed while a workflow requirement was missed. The [per-team CSV](interactive/release-h-economy.csv) separates coordinator and worker tokens, cached input, command counts, effort, timing and outcome.

## Missed checks

- On wayfinding arrow substitutions, Lane missed a workflow check. The captured final worker reply omitted the required `WORKER_FINISHED` marker. The external grade, worker ownership and coordinator checks passed. The Lane ledger recorded `failed`.

The host also reported an interaction with the existing coordinator. Its message body was unavailable. The workflow check used the captured final worker reply, as specified before the study.

## Timing and usage

These totals use all 8 completed pairs, including any missed workflow checks. The coordinator’s turn includes the worker wait. Process time also covers setup, verification and any Lane settlement. Up to two teams ran concurrently. The campaign elapsed time was 467.7 seconds.

| Measure | Native | Lane Economy | Lane change |
| --- | ---: | ---: | --- |
| Coordinator tokens | 743,468 | 761,406 | 2.41% higher |
| Worker tokens | 582,045 | 678,100 | 16.50% higher |
| Combined tokens | 1,325,513 | 1,439,506 | 8.60% higher |
| Cached input | 1,003,390 | 1,150,301 | 14.64% higher |
| Uncached input plus output | 322,123 | 289,205 | 10.22% lower |
| Coordinator Standard equivalent | 43.7171 | 43.5001 | 0.50% lower |
| Worker Standard equivalent | 42.6718 | 3.3965 | 92.04% lower |
| Combined Standard equivalent | 86.3889 | 46.8966 | 45.71% lower |
| Model-specific estimate without cache | 277.0330 | 170.8462 | 38.33% lower |
| Coordinator turn seconds | 430.5742 | 407.9054 | 5.26% lower |
| Process seconds | 453.7794 | 432.1429 | 4.77% lower |

Lane had a lower Standard-rate estimate on 8/8 pairs, a lower token count on 0/8 and a shorter process time on 6/8. Cached input accounted for 76.6% of native input and 80.8% of Lane input.

Standard equivalents apply the [recorded OpenAI rates](https://learn.chatgpt.com/docs/pricing#token-rates) to each actor’s uncached input, cached input and output. Reasoning tokens are included in output and each actor is counted once. The no-cache estimate holds token counts fixed and prices input as uncached at each observed model’s rates. Neither estimate establishes a bill or an attributable change in the shared account balance.

## Sensitivity to task mix

| Subset | Pairs | Process time | Tokens | Standard equivalent |
| --- | ---: | --- | --- | --- |
| Routine code | 6 | 8.91% lower | 4.39% higher | 45.70% lower |
| Mechanical changes | 2 | 8.74% higher | 20.53% higher | 45.77% lower |
| Native first | 4 | 4.60% lower | 7.19% higher | 43.10% lower |
| Lane first | 4 | 4.94% lower | 9.93% higher | 48.29% lower |
| Both passed strict checks | 7 | 7.14% lower | 5.96% higher | 45.83% lower |

Changes use the native total in each subset as the denominator. These small, overlapping subsets are descriptive. There was one draw per task and arm. Differences combine worker choice, skill context, caching and coordination. They cannot isolate a single cause or establish general savings.

Resampling the 8 complete task pairs gave a descriptive 95% interval of -10.97% to +1.95% for process time and -52.56% to -41.18% for the Standard equivalent. These are percentile ranges for the ratio of sums across all 16,777,216 ordered resamples of this task set.

## Controls and scope

Six routine coding assignments and two mechanical substitutions used eight fresh private Python fixtures, three spanning two modules. Four pairs started with each arm. A single fresh worker implemented and checked the change. The coordinator waited, then checked the diff and ran independent assertions. Across arms the task, starter tree, scope, specialist perspective and hidden tests matched. Model tools had a restricted task-only workspace with no network, approvals, MCP or additional workers. The Lane arm also had a typed skill invocation and read-only access to the verified distribution.

All coordinators and native workers used GPT-6.3 Astra High. Only Lane workers had explicit permission to adapt model and effort. The H archive’s own Economy route and reservation selected GPT-6.1 Terra Medium for routine code and GPT-6 Luna High for mechanical changes. The host supplied spawn, model, effort and lineage evidence. The controller supplied the same Python specialist description to both coordinators. This does not independently verify a custom profile body or the backend model service. Explicit, adapter-directed delegation was tested.

Eight references passed, eight starters failed and all six isolated file regressions failed. Sixteen no-turn admissions and eight synthetic grading controls ran before the study. Saved outputs were regraded in fresh nonroot containers with a fixed Python image, no network and no host mounts. The study kept all attempts and made no replacement model calls. Shell commands that returned a nonzero exit code totalled 0 for native and 3 for Lane. These commands are included in the original turn times and usage.

Every completed team used one coordinator turn and one worker turn. The strict check required host-confirmed settings, reconciled token counters, a final worker marker, matching worker and final files, and successful coordinator checks after worker completion. Lane also needed an accepted single-launch ledger outcome. The host warned both arms that its skill-discovery isolation feature was experimental. No provider charge estimate was returned.

Candidate H commit `db3ee059c4a1e26d66f07b2d4f34faa55b0df5cd`. Archive SHA-256 `c469107fbfe5a2320b0a22d1ad81a30cc7225c4374b98048d95c69d137e941c3`. Preregistered manifest SHA-256 `1640053c2a8370e7cf194abb20391fef73730353385b631d91df11cfd26c7243`. The earlier G trials and H direct study remain separate.
