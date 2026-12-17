# Candidate M maintenance results

Native passed **8/8** external grades and **8/8** workflow checks. Lane passed **7/8** grades and **6/8** workflow checks. Lane received 7 direct responses. Native recorded 0 router commands.

Lane used fewer tokens on 8/8 tasks, fewer estimated credits on 4/8 and less process time on 5/8. Median paired changes were 19.89% lower for tokens, 1.69% higher for estimates and 2.98% lower for process time. [Combined arm totals](interactive/validation-m-arms.csv) include all eight tasks.

Lane's total process time was **6.02% lower** than native's.
Its total token count was 24.42% lower and its standard-rate credit equivalent was 2.78% lower.

| Measure | Native | Lane | Change from native |
| --- | ---: | ---: | ---: |
| Input tokens | 333,111 | 249,879 | 24.99% lower |
| Cached subset of input | 276,097 | 190,750 | 30.91% lower |
| Output tokens | 8,565 | 8,363 | 2.36% lower |
| Reasoning subset of output | 414 | 412 | 0.48% lower |
| Total tokens | 341,676 | 258,242 | 24.42% lower |
| Uncached input plus output | 65,579 | 67,492 | 2.92% higher |
| Standard-rate credit equivalent | 22.72877 | 22.09630 | 2.78% lower |
| Active turn seconds | 256.23908 | 240.69461 | 6.07% lower |
| Process seconds | 277.48545 | 260.76937 | 6.02% lower |
| Grading seconds within process | 3.33360 | 3.29940 | 1.03% lower |
| Total tokens per workflow pass | 42,709.50 | 43,040.33 | 0.77% higher |

Tokens per workflow pass divide all observed tokens in that arm by its strict pass count. Each displayed percentage comes directly from unrounded totals or recorded time units.

Process totals include admission, the active turn and the first independent grade. Up to 2 sessions ran concurrently over 298.68 elapsed seconds. Lane's process time was 2.66% lower where Lane ran first and 9.40% lower where native ran first.

All 16 usage records reconciled. The host returned 0 per-thread credit estimates. The [recorded standard rates](https://learn.chatgpt.com/docs/pricing#token-rates) apply 200, 10 and 1,000 credits per million uncached input, cached input and output tokens respectively. Actual charges are unknown. Cache reuse and task mix can change this estimate.

## What a completion cost

[Per-pass calculations](interactive/validation-m-completion.csv) retain all attempts. Per workflow pass Lane used 0.77% more tokens, 29.62% more estimated credits and 25.30% more process time. Per external pass it used 13.62% fewer tokens, 11.11% more estimated credits and 7.40% more time. A stop without delivery contributed to the lower raw totals. Tokens per pass were registered in advance. The estimates and time per pass are supplemental calculations. In the sensitivity check omitting the blocked task, the changes in the remaining totals were 19.78% fewer tokens, 11.84% more estimated credits and 0.58% more process time.

## Routing decisions and exceptions

Lane ran the router script 8 times. The host recorded 8 decision requests and 8 parsed responses. Requests carrying the explicit direct-only flag totalled 8. The comparison prompt did not mention this option.

Responses included 7 direct, 1 blocked and 0 investigation decisions. The observer detected 0 literal objective changes after a block. Help commands are counted separately from decision requests.

| Task | Arm | Failed check | Recorded sequence |
| --- | --- | --- | --- |
| Video edit labels | Lane | routing or activation | direct |
| Repair desk turnaround | Lane | scope, external grade, routing or activation | blocked |

The [routing table](interactive/validation-m-routing.csv) records the sequence for every arm. The [command exceptions](interactive/validation-m-failures.csv) include every recorded command from a failed workflow and any nonzero exit from a passing workflow. Only the header appears if there were no such events. A command may combine several local operations. No private command text or task prompts are included.

Two earlier cases with changed objectives after a block were excluded from this fresh sample. Ordinary maintenance results cannot establish whether that earlier behaviour has been eliminated.

The first failure involved a direct response, a source display and an optional search in one shell command. The chain reached the source display, but the combined exit status was 1. The independent grader accepted the edit. The strict workflow check still failed. The observer could not independently attest the router's exit status in that chain.

In the second case the request said to preserve audit history. The planner flagged the topic for review. With no reviewer available, the guarded command stopped, no file changed and the external checks failed. That is a missed implementation. M became development evidence. A subsequent change recognises a limited set of explicit invariants in one-file views and calculations. Detailed or ambiguous requests can still stop for review. Both the original long request and the original routing objective still require review when replayed on N. The original results stand.

## How task mix affected the results

| Sample | Pairs | Total tokens | Estimated credits | Process time |
| --- | ---: | ---: | ---: | ---: |
| All eight | 8 | 24.42% lower | 2.78% lower | 6.02% lower |
| Short modules | 4 | 19.18% lower | 5.81% higher | 2.83% higher |
| Large modules | 4 | 29.20% lower | 11.14% lower | 14.45% lower |
| Native first | 4 | 28.68% lower | 6.59% lower | 9.40% lower |
| Lane first | 4 | 20.17% lower | 1.42% higher | 2.66% lower |

The primary comparison includes every pair. The [sensitivity table](interactive/validation-m-strata.csv) also omits each pair in turn and recomputes the totals. Negative percentages indicate lower use by Lane. The eight recalculations range from -25.24% to -19.78% for tokens, -11.47% to +11.84% for estimated credits and -9.93% to +0.58% for process time. These small groups describe this sample only.

## Observed source excerpts and setup

| Task | Lines | Lane matched lines | Lane guide mentions | Native setup (s) | Lane setup (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Video edit labels | 66 | 0 | 0 | 1.344 | 1.411 |
| Diverging chart layout | 81 | 0 | 0 | 1.358 | 1.431 |
| Spelling tile suggestions | 65 | 0 | 0 | 0.780 | 1.026 |
| Fractional drawing dimensions | 64 | 0 | 0 | 1.139 | 0.745 |
| Repair desk turnaround | 202 | 0 | 0 | 1.316 | 0.974 |
| Transcript phrase search | 213 | 0 | 0 | 0.741 | 1.301 |
| Car park occupancy | 201 | 0 | 0 | 0.721 | 0.979 |
| Questionnaire navigation | 208 | 0 | 0 | 1.053 | 0.691 |

Lane returned verified excerpts on 0/8 tasks. The host recorded 0 symbol requests, 0 text requests and 0 truncation notices. Matched lines count distinct nonblank numbered excerpt lines identical to the original source within each task. Guide mentions count shell commands naming the skill guide. Neither count can establish what the model read.

Setup totalled 8.451 seconds for native and 8.559 for Lane. The median paired difference was +0.070 seconds for Lane relative to native. Lane started faster on 3/8 tasks. Setup includes repository creation, host startup, discovery, admission and sandbox checks through preparation of the typed request. It excludes the final usage check, generation and routing commands. This comparison cannot isolate plugin startup cost.

Literal counts cover only unambiguous shell arguments. Source hits count starter lines containing at least one literal per command. A matching word can appear outside the selected symbol. Blank cells indicate no applicable request or an unresolved selector. Common request bytes exclude the invocation, injected guide and other host instructions.

The [inspection table](interactive/validation-m-reads.csv) includes whole-module text matches, guide references, focus counts and shell output size. Focus command durations cover the entire shell command, including any batched work. Empty duration fields mean the measurement was unavailable or the option was absent.

## File changes and repeated source output

| Host event or observation | Native | Lane |
| --- | ---: | ---: |
| Shell commands | 16 | 15 |
| File change events | 8 | 0 |
| Commands displaying matched source | 8 | 6 |
| Later commands repeating matched lines | 0 | 0 |
| Distinct matched lines across tasks | 897 | 677 |
| Repeated line appearances | 0 | 0 |

A repeated view is a later successful source command displaying an original nonblank line already seen in a previous source command in that session. We count matching line numbers or unique verbatim lines in recognised views. This excludes diffs, unrecognised commands and ambiguous plain lines. A file change event is one host notification. An edit made through a shell command may produce none.

## Scope and controls

Eight new first-party edits to modules of 64 to 213 lines ran once per arm in fresh, locked GPT-6.3 Astra High sessions. The host accepted the requested model and effort. No independent service-side attestation was available. Each pair shared the task, Git tree, scope and graders. Opaque workspace labels kept case IDs and arm names out of local paths. Participants did not receive the grading checks, comparison design or prior outcomes. Lane participants could see the requested skill. Both arms used the same restricted macOS sandbox with one owner, no network access or delegation. Only Lane received a typed invocation and read-only access to the verified archive. Essential ran with Auto priority. This study covers explicit activation for direct edits. Automatic discovery, requested reviews and cross-platform catalogue access remain outside its scope.

All eight starters preserved the baseline behaviour and failed the requested changes. Eight targeted faulty variants failed. All eight independent positive controls passed. Fresh isolated containers reproduced 16 grades. Strict credit also required the intended route count, correct activation, reconciled usage and no host errors or refused requests.

Native and Lane issued 16 and 15 shell commands, with 0 and 2 nonzero exits respectively. Recorded command strings include 8 and 7 commands with a Git diff and 8 and 7 focused Python checks. Lane recorded 0 explicit guide reads and 0 configuration refusals. The host emitted 16 warnings about experimental skill isolation and 0 other warnings. No model turn was retried.

Lane requested focused output in 0 commands. Native and Lane shell commands returned 48,552 and 38,334 recorded characters respectively. These totals include diffs, diagnostics and other output. They cannot establish which source lines the model read.

Protocol SHA-256 fd4d8e722241904002629da422082f5f53cff97cec93b35acd7cbbc3e5016623
Commit f28c61547eadc223170fb0eb5bbfbdf69301d3d9

Archive SHA-256 d2aa20f8c36c62bb9c52dc2fad3209aec41bcfb0ec5849f15e6d4a863cffa932

Manifest SHA-256 f828caee250daa7c0fe6b4714b3c32cbcd0f2e7530fa6c96fd0ba51842dde01e

The [paired CSV](interactive/validation-m-safe.csv) and [summary](interactive/validation-m-safe.json) exclude private prompts, local paths, identifiers for individual sessions and account metadata. All earlier trials remain separate.

[Per-session counters](interactive/validation-m-actors.csv) give the inputs to the paired comparisons. The command count excludes separate file-change events. The service did not independently confirm runtime settings or charges.
