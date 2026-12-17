# Candidate I on larger modules

Native passed **6/6** external grades and **6/6** workflow checks. Lane passed **6/6** grades and **6/6** workflow checks. Lane used 6 routing commands and received 6 direct responses. Native used 0 routing commands.

Lane's total process time was **10.60% lower** than native's.
Its total token count was 0.39% lower and its standard-rate credit equivalent was 2.00% lower. The latter was lower on 2 of six tasks.

| Measure | Native | Lane | Change from native |
| --- | ---: | ---: | ---: |
| Input tokens | 359,270 | 359,401 | 0.04% higher |
| Cached subset of input | 309,869 | 304,307 | 1.79% lower |
| Output tokens | 11,267 | 9,698 | 13.93% lower |
| Reasoning subset of output | 1,738 | 797 | 54.14% lower |
| Total tokens | 370,537 | 369,099 | 0.39% lower |
| Uncached input plus output | 60,668 | 64,792 | 6.80% higher |
| Standard-rate credit equivalent | 24.24589 | 23.75987 | 2.00% lower |
| Active turn seconds | 303.25527 | 267.13826 | 11.91% lower |
| Process seconds | 318.04897 | 284.34858 | 10.60% lower |
| Grading seconds within process | 2.86070 | 2.60390 | 8.98% lower |

Process totals include admission, the active turn and the first independent grade. Up to 2 sessions ran concurrently over 350.01 elapsed seconds. Lane's process time was 15.44% higher where Lane ran first and 25.98% lower where native ran first.

All 12 usage records reconciled. The host returned 0 per-thread credit estimates. The [recorded standard rates](https://learn.chatgpt.com/docs/pricing#token-rates) apply 200, 10 and 1,000 credits per million uncached input, cached input and output tokens respectively. Actual charges are unknown. Cache reuse and task mix can change this estimate.

## Observed source excerpts and setup

| Task | Lines | Lane matched lines | Lane guide mentions | Native setup (s) | Lane setup (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reading room catalogue | 252 | 117 | 0 | 0.855 | 1.119 |
| Subtitle timeline editing | 222 | 128 | 0 | 1.337 | 0.954 |
| Project notebook summaries | 219 | 18 | 0 | 0.773 | 0.943 |
| Layout layer hierarchy | 214 | 133 | 0 | 0.941 | 1.035 |
| Survey grid location | 210 | 140 | 0 | 1.348 | 2.376 |
| Workshop waiting lists | 191 | 90 | 0 | 0.947 | 1.333 |

Lane returned verified excerpts on 6/6 tasks. The host recorded 6 focus requests and 3 truncation notices. Matched lines count distinct nonblank numbered excerpt lines identical to the original source within each task. Guide mentions count shell commands naming the skill guide. Neither count can establish what the model read.

Setup totalled 6.202 seconds for native and 7.761 for Lane. The median paired difference was +0.217 seconds for Lane relative to native. Lane started faster on 1/6 tasks. Setup includes repository creation, host startup, discovery, admission and sandbox checks through preparation of the typed request. It excludes the final usage check, generation and routing commands. This comparison cannot isolate plugin startup cost.

The [inspection table](interactive/context-i-reads.csv) includes whole-module text matches, guide references, focus counts and shell output size. Focus command durations cover the entire shell command, including any batched work. Empty duration fields mean the measurement was unavailable or the option was absent.

## Scope and controls

Six new first-party edits to modules of 191 to 252 lines ran once per arm in fresh, locked GPT-6.3 Astra High sessions. The host accepted the requested model and effort. No independent service-side attestation was available. Each pair shared the task, Git tree, scope and graders. Both arms used the same restricted macOS sandbox with one owner, no network access or delegation. Only Lane received a typed invocation and read-only access to the verified archive. Essential ran with Auto priority. This study covers explicit activation for direct edits. Automatic discovery, requested reviews and cross-platform catalogue access remain outside its scope.

All six starters preserved the baseline behaviour and failed the requested changes. Six targeted faulty variants failed. All six independent positive controls passed. Fresh isolated containers reproduced 12 grades. Strict credit also required the intended route count, correct activation, reconciled usage and no host errors or refused requests.

Native and Lane issued 17 and 18 shell commands, with 2 and 0 nonzero exits respectively. The command records show 9 and 6 scoped diff commands and 9 and 6 focused Python checks. Lane recorded 0 explicit guide reads and 0 configuration refusals. The host emitted 12 warnings about experimental skill isolation and 0 other warnings. No model turn was retried.

Lane used the focus option in 6 commands. Native and Lane shell commands returned 63,372 and 63,726 recorded characters respectively. These totals include diffs, diagnostics and other output. They cannot establish which source lines the model read.

Commit ba938bb7575cc876770bd0f8e0c42bd2b7605db1

Archive SHA-256 d42e43a4f9087e73c6169546d699302211923629c018e9f8ce78fd59dfb64590

Manifest SHA-256 053d65dce1e46b5649f139fa6b7716a31f5799bee076d0e01345ba7634c556e9

The [paired CSV](interactive/context-i-safe.csv) and [summary](interactive/context-i-safe.json) exclude private prompts, local paths, identifiers for individual sessions and account metadata. All earlier trials remain separate.

[Per-session counters](interactive/context-i-actors.csv) give the inputs to the paired comparisons. The command count excludes separate file-change events. The service did not independently confirm runtime settings or charges.
