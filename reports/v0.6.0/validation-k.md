# Candidate K maintenance results

Native passed **6/6** external grades and **6/6** workflow checks. Lane passed **6/6** grades and **6/6** workflow checks. Lane used 6 routing commands and received 6 direct responses. Native used 0 routing commands.

Lane used fewer tokens on 1/6 tasks, fewer estimated credits on 3/6 and less process time on 2/6. Median paired changes were 24.94% higher for tokens, 10.55% lower for estimates and 6.11% higher for process time. [Combined arm totals](interactive/validation-k-arms.csv) include all six tasks.

Lane's total process time was **0.62% higher** than native's.
Its total token count was 10.98% higher and its standard-rate credit equivalent was 3.36% lower.

| Measure | Native | Lane | Change from native |
| --- | ---: | ---: | ---: |
| Input tokens | 309,413 | 344,273 | 11.27% higher |
| Cached subset of input | 253,097 | 293,185 | 15.84% higher |
| Output tokens | 7,472 | 7,403 | 0.92% lower |
| Reasoning subset of output | 332 | 177 | 46.69% lower |
| Total tokens | 316,885 | 351,676 | 10.98% higher |
| Uncached input plus output | 63,788 | 58,491 | 8.30% lower |
| Standard-rate credit equivalent | 21.26617 | 20.55245 | 3.36% lower |
| Active turn seconds | 220.95226 | 222.15793 | 0.55% higher |
| Process seconds | 235.48981 | 236.95463 | 0.62% higher |
| Grading seconds within process | 2.60600 | 2.61800 | 0.46% higher |

Process totals include admission, the active turn and the first independent grade. Up to 2 sessions ran concurrently over 253.94 elapsed seconds. Lane's process time was 7.24% lower where Lane ran first and 8.85% higher where native ran first.

All 12 usage records reconciled. The host returned 0 per-thread credit estimates. The [recorded standard rates](https://learn.chatgpt.com/docs/pricing#token-rates) apply 200, 10 and 1,000 credits per million uncached input, cached input and output tokens respectively. Actual charges are unknown. Cache reuse and task mix can change this estimate.

## How task mix affected the results

| Sample | Pairs | Total tokens | Estimated credits | Process time |
| --- | ---: | ---: | ---: | ---: |
| All six | 6 | 10.98% higher | 3.36% lower | 0.62% higher |
| Short modules | 2 | 29.20% higher | 26.91% lower | 16.28% higher |
| Large modules | 4 | 3.52% higher | 8.46% higher | 5.59% lower |
| Native first | 3 | 25.33% higher | 8.27% higher | 8.85% higher |
| Lane first | 3 | 1.64% lower | 13.18% lower | 7.24% lower |

The primary comparison includes every pair. The [sensitivity table](interactive/validation-k-strata.csv) also omits each pair in turn and recomputes the totals. Negative percentages indicate lower use by Lane. The six recalculations range from +7.75% to +21.91% for tokens, -12.58% to +9.25% for estimated credits and -3.42% to +9.82% for process time. These small groups describe this sample only.

## Observed source excerpts and setup

| Task | Lines | Lane matched lines | Lane guide mentions | Native setup (s) | Lane setup (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Image crop orientation | 76 | 13 | 0 | 0.859 | 0.714 |
| Rotatable parcel limits | 73 | 13 | 0 | 1.256 | 0.829 |
| Overnight ferry departures | 386 | 28 | 0 | 0.878 | 0.908 |
| Dropped quiz questions | 360 | 24 | 0 | 0.864 | 0.871 |
| Clay batch returns | 307 | 17 | 0 | 1.043 | 1.027 |
| Local website backlinks | 353 | 128 | 0 | 0.881 | 1.572 |

Lane returned verified excerpts on 6/6 tasks. The host recorded 6 symbol requests, 0 text requests and 1 truncation notice. Matched lines count distinct nonblank numbered excerpt lines identical to the original source within each task. Guide mentions count shell commands naming the skill guide. Neither count can establish what the model read.

Setup totalled 5.781 seconds for native and 5.921 for Lane. The median paired difference was -0.004 seconds for Lane relative to native. Lane started faster on 3/6 tasks. Setup includes repository creation, host startup, discovery, admission and sandbox checks through preparation of the typed request. It excludes the final usage check, generation and routing commands. This comparison cannot isolate plugin startup cost.

Literal counts cover only unambiguous shell arguments. Source hits count starter lines containing at least one literal per command. A matching word can appear outside the selected symbol. Blank cells indicate no applicable request or an unresolved selector. Common request bytes exclude the invocation, injected guide and other host instructions.

The [inspection table](interactive/validation-k-reads.csv) includes whole-module text matches, guide references, focus counts and shell output size. Focus command durations cover the entire shell command, including any batched work. Empty duration fields mean the measurement was unavailable or the option was absent.

## Scope and controls

Six new first-party edits to modules of 73 to 386 lines ran once per arm in fresh, locked GPT-6.3 Astra High sessions. The host accepted the requested model and effort. No independent service-side attestation was available. Each pair shared the task, Git tree, scope and graders. Opaque workspace labels kept case IDs and arm names out of local paths. Participants did not receive the grading checks, comparison design or prior outcomes. Lane participants could see the requested skill. Both arms used the same restricted macOS sandbox with one owner, no network access or delegation. Only Lane received a typed invocation and read-only access to the verified archive. Essential ran with Auto priority. This study covers explicit activation for direct edits. Automatic discovery, requested reviews and cross-platform catalogue access remain outside its scope.

All six starters preserved the baseline behaviour and failed the requested changes. Six targeted faulty variants failed. All six independent positive controls passed. Fresh isolated containers reproduced 12 grades. Strict credit also required the intended route count, correct activation, reconciled usage and no host errors or refused requests.

Native and Lane issued 15 and 19 shell commands, with 0 and 0 nonzero exits respectively. The command records show 7 and 6 scoped diff commands and 7 and 6 focused Python checks. Lane recorded 0 explicit guide reads and 0 configuration refusals. The host emitted 12 warnings about experimental skill isolation and 0 other warnings. No model turn was retried.

Lane used the focus option in 6 commands. Native and Lane shell commands returned 62,022 and 60,691 recorded characters respectively. These totals include diffs, diagnostics and other output. They cannot establish which source lines the model read.

Commit 05e665a8eba08cac97b2f55c4c7c7d88b366a619

Archive SHA-256 03bb927b1a8ed7e078d6ca96635f5bd11b86de34a0ff98324fca41c7f9dd7d17

Manifest SHA-256 8d4564b13bc76f7a979e949561e26ad84a7ac43f79ddacee18a97dc896651258

The [paired CSV](interactive/validation-k-safe.csv) and [summary](interactive/validation-k-safe.json) exclude private prompts, local paths, identifiers for individual sessions and account metadata. All earlier trials remain separate.

[Per-session counters](interactive/validation-k-actors.csv) give the inputs to the paired comparisons. The command count excludes separate file-change events. The service did not independently confirm runtime settings or charges.
