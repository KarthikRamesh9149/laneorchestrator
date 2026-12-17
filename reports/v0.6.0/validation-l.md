# Candidate L maintenance results

Native passed **8/8** external grades and **8/8** workflow checks. Lane passed **8/8** grades and **7/8** workflow checks. Lane ran the router script 11 times. Ten calls produced decisions and one printed help. Native used 0 routing commands.

Lane used fewer tokens on 6/8 tasks, fewer estimated credits on 3/8 and less process time on 3/8. Median paired changes were 19.95% lower for tokens, 3.47% higher for estimates and 2.54% higher for process time. [Combined arm totals](interactive/validation-l-arms.csv) include all eight tasks.

Lane's total process time was **0.74% higher** than native's.
Its total token count was 11.38% lower and its standard-rate credit equivalent was 9.86% higher.

| Measure | Native | Lane | Change from native |
| --- | ---: | ---: | ---: |
| Input tokens | 367,958 | 323,967 | 11.96% lower |
| Cached subset of input | 323,705 | 271,826 | 16.03% lower |
| Output tokens | 9,312 | 10,363 | 11.29% higher |
| Reasoning subset of output | 298 | 233 | 21.81% lower |
| Total tokens | 377,270 | 334,330 | 11.38% lower |
| Uncached input plus output | 53,565 | 62,504 | 16.69% higher |
| Standard-rate credit equivalent | 21.39965 | 23.50946 | 9.86% higher |
| Active turn seconds | 275.92722 | 280.90830 | 1.81% higher |
| Process seconds | 297.68301 | 299.87302 | 0.74% higher |
| Grading seconds within process | 3.66130 | 3.22460 | 11.93% lower |
| Total tokens per workflow pass | 47,158.75 | 47,761.43 | 1.28% higher |

Tokens per workflow pass divide all observed tokens in that arm by its strict pass count. Each displayed percentage comes directly from unrounded totals or recorded time units.

Process totals include admission, the active turn and the first independent grade. Up to 2 sessions ran concurrently over 325.37 elapsed seconds. Lane's process time was 5.80% higher where Lane ran first and 4.68% lower where native ran first.

All 16 usage records reconciled. The host returned 0 per-thread credit estimates. The [recorded standard rates](https://learn.chatgpt.com/docs/pricing#token-rates) apply 200, 10 and 1,000 credits per million uncached input, cached input and output tokens respectively. Actual charges are unknown. Cache reuse and task mix can change this estimate.

## Why a working edit failed the workflow check

The [event table](interactive/validation-l-routes.csv) records a block, a help command, an investigation and finally a direct decision for the trip reimbursement task. The original objective mentioned recorded payments. The assistant then recast it as a calculation and changed the wording again. The grader accepted the code. That sequence violated the single-decision rule. The review queue task recovered from a nonzero shell exit within its original turn. Both costs remain in the totals.

A [previous session](interactive/direct-g.csv) also changed its objective after a block. Release builds after L added an explicit stop for guarded edit commands on blocked and investigation-only routes. The guard does not control later independent shell commands. L therefore became development evidence.

Both arms used separate restricted macOS workspaces with GPT-6.3 Astra High and the same single-owner requirements. Lane ran through an explicit Essential Auto invocation. The host accepted the settings. Each arm went first twice within each preselected size group. All 16 outputs were regraded in independent containers. No model retry was allowed.

## How task mix affected the results

| Sample | Pairs | Total tokens | Estimated credits | Process time |
| --- | ---: | ---: | ---: | ---: |
| All eight | 8 | 11.38% lower | 9.86% higher | 0.74% higher |
| Short modules | 4 | 28.33% lower | 1.23% higher | 9.10% lower |
| Large modules | 4 | 4.88% higher | 16.27% higher | 9.81% higher |
| Native first | 4 | 28.93% lower | 0.68% higher | 4.68% lower |
| Lane first | 4 | 7.23% higher | 17.86% higher | 5.80% higher |

The primary comparison includes every pair. The [sensitivity table](interactive/validation-l-strata.csv) also omits each pair in turn and recomputes the totals. Negative percentages indicate lower use by Lane. The eight recalculations range from -23.13% to -6.67% for tokens, -2.11% to +13.77% for estimated credits and -4.70% to +6.25% for process time. These small groups describe this sample only.

## Observed source excerpts and setup

| Task | Lines | Lane matched lines | Lane guide mentions | Native setup (s) | Lane setup (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Map colour ramps | 67 | 0 | 0 | 0.812 | 0.985 |
| Contact card interchange | 86 | 0 | 0 | 0.809 | 0.839 |
| Practice streaks | 73 | 0 | 0 | 0.913 | 1.190 |
| Citation labels | 73 | 0 | 0 | 1.166 | 0.888 |
| Discussion mentions | 209 | 0 | 0 | 1.068 | 1.262 |
| Review queue selection | 202 | 0 | 0 | 0.943 | 0.988 |
| Trip reimbursements | 197 | 0 | 0 | 0.924 | 0.940 |
| Field visit frequency | 204 | 0 | 0 | 0.942 | 1.276 |

Lane returned verified excerpts on 0/8 tasks. The host recorded 0 symbol requests, 0 text requests and 0 truncation notices. Matched lines count distinct nonblank numbered excerpt lines identical to the original source within each task. Guide mentions count shell commands naming the skill guide. Neither count can establish what the model read.

Setup totalled 7.576 seconds for native and 8.368 for Lane. The median paired difference was +0.109 seconds for Lane relative to native. Lane started faster on 1/8 tasks. Setup includes repository creation, host startup, discovery, admission and sandbox checks through preparation of the typed request. It excludes the final usage check, generation and routing commands. This comparison cannot isolate plugin startup cost.

Literal counts cover only unambiguous shell arguments. Source hits count starter lines containing at least one literal per command. A matching word can appear outside the selected symbol. Blank cells indicate no applicable request or an unresolved selector. Common request bytes exclude the invocation, injected guide and other host instructions.

The [inspection table](interactive/validation-l-reads.csv) includes whole-module text matches, guide references, focus counts and shell output size. Focus command durations cover the entire shell command, including any batched work. Empty duration fields mean the measurement was unavailable or the option was absent.

## File changes and repeated source output

| Host event or observation | Native | Lane |
| --- | ---: | ---: |
| Shell commands | 19 | 20 |
| File change events | 8 | 0 |
| Commands displaying matched source | 8 | 8 |
| Later commands repeating matched lines | 0 | 0 |
| Distinct matched lines across tasks | 918 | 918 |
| Repeated line appearances | 0 | 0 |

A repeated view is a later successful source command displaying an original nonblank line already seen in a previous source command in that session. We count matching line numbers or unique verbatim lines in recognised views. This excludes diffs, unrecognised commands and ambiguous plain lines. A file change event is one host notification. An edit made through a shell command may produce none.

## Scope and controls

Eight new first-party edits to modules of 67 to 209 lines ran once per arm in fresh, locked GPT-6.3 Astra High sessions. The host accepted the requested model and effort. No independent service-side attestation was available. Each pair shared the task, Git tree, scope and graders. Opaque workspace labels kept case IDs and arm names out of local paths. Participants did not receive the grading checks, comparison design or prior outcomes. Lane participants could see the requested skill. Both arms used the same restricted macOS sandbox with one owner, no network access or delegation. Only Lane received a typed invocation and read-only access to the verified archive. Essential ran with Auto priority. This study covers explicit activation for direct edits. Automatic discovery, requested reviews and cross-platform catalogue access remain outside its scope.

All eight starters preserved the baseline behaviour and failed the requested changes. Eight targeted faulty variants failed. All eight independent positive controls passed. Fresh isolated containers reproduced 16 grades. Strict credit also required the intended route count, correct activation, reconciled usage and no host errors or refused requests.

Native and Lane issued 19 and 20 shell commands, with 0 and 1 nonzero exits respectively. Recorded command strings include 8 and 9 commands with a Git diff and 8 and 9 focused Python checks. Lane recorded 0 explicit guide reads and 0 configuration refusals. The host emitted 16 warnings about experimental skill isolation and 0 other warnings. No model turn was retried.

Lane requested focused output in 0 commands. Native and Lane shell commands returned 51,185 and 59,821 recorded characters respectively. These totals include diffs, diagnostics and other output. They cannot establish which source lines the model read.

Commit c50ffd2057a77cebbdf7650ad293d3cd99656acb

Archive SHA-256 9dce88109d7b6dd5a705d45389d1bf9b80d84a714683e6563f86b1aa918c813c

Manifest SHA-256 ea0eceaece4d17edacda91bf7ecd77824231c8971d1655edf94b80d6e9823e1d

The [paired CSV](interactive/validation-l-safe.csv) and [summary](interactive/validation-l-safe.json) exclude private prompts, local paths, identifiers for individual sessions and account metadata. All earlier trials remain separate.

[Per-session counters](interactive/validation-l-actors.csv) give the inputs to the paired comparisons. The command count excludes separate file-change events. The service did not independently confirm runtime settings or charges.
