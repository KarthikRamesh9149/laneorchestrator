# Candidate N maintenance results

Native passed **8/8** external grades and **8/8** workflow checks. Lane passed **8/8** grades and **8/8** workflow checks. Lane received 8 direct responses. Native recorded 0 router commands.

Lane used fewer tokens on 8/8 tasks, fewer estimated credits on 4/8 and less process time on 5/8. Median paired changes were 20.04% lower for tokens, 1.16% higher for estimates and 4.12% lower for process time. [Combined arm totals](interactive/validation-n-arms.csv) include all eight tasks.

Lane's total process time was **8.07% lower** than native's.
Its total token count was 25.14% lower and its standard-rate credit equivalent was 5.35% lower.

| Measure | Native | Lane | Change from native |
| --- | ---: | ---: | ---: |
| Input tokens | 353,647 | 262,592 | 25.75% lower |
| Cached subset of input | 307,295 | 215,964 | 29.72% lower |
| Output tokens | 9,810 | 9,484 | 3.32% lower |
| Reasoning subset of output | 993 | 795 | 19.94% lower |
| Total tokens | 363,457 | 272,076 | 25.14% lower |
| Uncached input plus output | 56,162 | 56,112 | 0.09% lower |
| Standard-rate credit equivalent | 22.15335 | 20.96924 | 5.35% lower |
| Active turn seconds | 295.97412 | 271.61061 | 8.23% lower |
| Process seconds | 318.13303 | 292.46825 | 8.07% lower |
| Grading seconds within process | 3.62840 | 3.59060 | 1.04% lower |
| Tokens per external pass | 45,432.13 | 34,009.50 | 25.14% lower |
| Credit equivalent per external pass | 2.76917 | 2.62116 | 5.35% lower |
| Process seconds per external pass | 39.76663 | 36.55853 | 8.07% lower |
| Tokens per workflow pass | 45,432.13 | 34,009.50 | 25.14% lower |
| Credit equivalent per workflow pass | 2.76917 | 2.62116 | 5.35% lower |
| Process seconds per workflow pass | 39.76663 | 36.55853 | 8.07% lower |

Per-pass measures divide all recorded use in an arm by its external or workflow passes. A stopped task still contributes its observed usage. Credit and time per pass are supplementary. Each displayed percentage comes directly from unrounded totals or recorded time units.

Process totals include admission, the active turn and the first independent grade. Up to 2 sessions ran concurrently over 342.80 elapsed seconds. Lane's process time was 14.49% lower where Lane ran first and 0.50% higher where native ran first.

All 16 usage records reconciled. The host returned 0 per-thread credit estimates. The [recorded standard rates](https://learn.chatgpt.com/docs/pricing#token-rates) apply 200, 10 and 1,000 credits per million uncached input, cached input and output tokens respectively. Actual charges are unknown. Cache reuse and task mix can change this estimate.

## Routing decisions and exceptions

Lane ran the router script 8 times. The host recorded 8 decision requests and 8 parsed responses. Requests carrying the explicit direct-only flag totalled 8. The comparison prompt did not mention this option.

Responses included 8 direct, 0 blocked and 0 investigation decisions. The observer detected 0 literal objective changes after a block. Help commands are counted separately from decision requests.

All sixteen workflow checks passed.

The [routing table](interactive/validation-n-routing.csv) records the sequence for every arm. The [command exceptions](interactive/validation-n-failures.csv) include every recorded command from a failed workflow and any nonzero exit from a passing workflow. Only the header appears if there were no such events. A command may combine several local operations. No private command text or task prompts are included.

Two earlier cases with changed objectives after a block were excluded from this fresh sample. Ordinary maintenance results cannot establish whether that earlier behaviour has been eliminated.

## What the host reported about shell commands

The host supplied 0 separate router action statuses. The router ran alone in 0 further commands with a reported exit code. A router-specific exit status was unavailable for 8 commands. Direct responses appeared in 0 nonzero compound shell commands.

The [command status table](interactive/validation-n-status.csv) distinguishes overall status from any observed router status. In 7 simple conditional chains, the original source appeared after the direct response. This is evidence that a subsequent display ran. It supplies no individual exit code. The registered score still uses the full shell command’s status.

## How task mix affected the results

| Sample | Pairs | Total tokens | Estimated credits | Process time |
| --- | ---: | ---: | ---: | ---: |
| All eight | 8 | 25.14% lower | 5.35% lower | 8.07% lower |
| Short modules | 4 | 24.37% lower | 0.26% higher | 7.79% lower |
| Large modules | 4 | 25.86% lower | 9.51% lower | 8.35% lower |
| Native first | 4 | 19.49% lower | 21.06% higher | 0.50% higher |
| Lane first | 4 | 30.01% lower | 23.18% lower | 14.49% lower |

The primary comparison includes every pair. The [sensitivity table](interactive/validation-n-strata.csv) also omits each pair in turn and recomputes the totals. Negative percentages indicate lower use by Lane. The eight recalculations range from -25.99% to -22.62% for tokens, -13.98% to +1.06% for estimated credits and -10.00% to -5.19% for process time. These small groups describe this sample only.

## Observed source excerpts and setup

| Task | Lines | Lane matched lines | Lane guide mentions | Native setup (s) | Lane setup (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Planar boundary centre | 57 | 0 | 0 | 0.999 | 1.139 |
| Board captures | 73 | 0 | 0 | 1.055 | 1.005 |
| Arcade token exchanges | 62 | 0 | 0 | 1.087 | 1.197 |
| Dice sum frequencies | 59 | 0 | 0 | 1.124 | 1.161 |
| Mixed product offers | 202 | 0 | 0 | 2.251 | 0.921 |
| Collection ordering | 196 | 0 | 0 | 1.420 | 1.221 |
| Knockout opening draw | 186 | 0 | 0 | 0.787 | 0.975 |
| Local sensor anomalies | 206 | 0 | 0 | 1.018 | 0.909 |

Lane returned verified excerpts on 0/8 tasks. The host recorded 0 symbol requests, 0 text requests and 0 truncation notices. Matched lines count distinct nonblank numbered excerpt lines identical to the original source within each task. Guide mentions count shell commands naming the skill guide. Neither count can establish what the model read.

Setup totalled 9.740 seconds for native and 8.528 for Lane. The median paired difference was -0.007 seconds for Lane relative to native. Lane started faster on 4/8 tasks. Setup includes repository creation, host startup, discovery, admission and sandbox checks through preparation of the typed request. It excludes the final usage check, generation and routing commands. This comparison cannot isolate plugin startup cost.

Literal counts cover only unambiguous shell arguments. Source hits count starter lines containing at least one literal per command. A matching word can appear outside the selected symbol. Blank cells indicate no applicable request or an unresolved selector. Common request bytes exclude the invocation, injected guide and other host instructions.

The [inspection table](interactive/validation-n-reads.csv) includes whole-module text matches, guide references, focus counts and shell output size. Focus command durations cover the entire shell command, including any batched work. Empty duration fields mean the measurement was unavailable or the option was absent.

## File changes and repeated source output

| Host event or observation | Native | Lane |
| --- | ---: | ---: |
| Shell commands | 17 | 16 |
| File change events | 9 | 0 |
| Commands displaying matched source | 8 | 8 |
| Later commands repeating matched lines | 0 | 0 |
| Distinct matched lines across tasks | 838 | 838 |
| Repeated line appearances | 0 | 0 |

A repeated view is a later successful source command displaying an original nonblank line already seen in a previous source command in that session. We count matching line numbers or unique verbatim lines in recognised views. This excludes diffs, unrecognised commands and ambiguous plain lines. A file change event is one host notification. An edit made through a shell command may produce none.

## Scope and controls

Eight new first-party edits to modules of 57 to 206 lines ran once per arm in fresh, locked GPT-6.3 Astra High sessions. The host accepted the requested model and effort. No independent service-side attestation was available. Each pair shared the task, Git tree, scope and graders. Opaque workspace labels kept case IDs and arm names out of local paths. Participants did not receive the grading checks, comparison design or prior outcomes. Lane participants could see the requested skill. Both arms used the same restricted macOS sandbox with one owner, no network access or delegation. Only Lane received a typed invocation and read-only access to the verified archive. Essential ran with Auto priority. This study covers explicit activation for direct edits. Automatic discovery, requested reviews and cross-platform catalogue access remain outside its scope.

All eight starters preserved the baseline behaviour and failed the requested changes. Eight targeted faulty variants failed. All eight independent positive controls passed. Fresh isolated containers reproduced 16 grades. Strict credit also required the intended route count, correct activation, reconciled usage and no host errors or refused requests.

Native and Lane issued 17 and 16 shell commands, with 0 and 0 nonzero exits respectively. Recorded command strings include 9 and 8 commands with a Git diff and 9 and 8 focused Python checks. Lane recorded 0 explicit guide reads and 0 configuration refusals. The host emitted 16 warnings about experimental skill isolation and 0 other warnings. No model turn was retried.

Lane requested focused output in 0 commands. Native and Lane shell commands returned 44,878 and 40,949 recorded characters respectively. These totals include diffs, diagnostics and other output. They cannot establish which source lines the model read.

Protocol SHA-256 499547daebed375d04640d37238a276a15251a5365f606eee33a9a53e031128b
Commit b6dea9caebeb3c478f93ed8108e2101cfc49ebaa

Archive SHA-256 6fae2181b1dbb0114abc581856f901e01c0107fbe3f751fb7a5bff444340399b

Manifest SHA-256 be9e6036d276a829c2c78ef619f62a4b84c104946381de2c53da96f04dc54f7d

The [paired CSV](interactive/validation-n-safe.csv) and [summary](interactive/validation-n-safe.json) exclude private prompts, local paths, identifiers for individual sessions and account metadata. All earlier trials remain separate.

[Per-session counters](interactive/validation-n-actors.csv) give the inputs to the paired comparisons. The command count excludes separate file-change events. The service did not independently confirm runtime settings or charges.
