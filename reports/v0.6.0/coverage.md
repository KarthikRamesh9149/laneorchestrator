# Coverage and results by benchmark family

The [source map](sources.csv) contains **1,101 distinct task IDs**, with 973 public tasks and 128 original engineering tasks. The plan assigns each ID one locked GPT-6.3 Astra High comparison between native Codex and Lane in Auto. The family totals describe the selected tasks across snapshots A–H. They do not measure one release or establish a leaderboard score.

The full export comprises 16 registrations in 17 CSVs. Two EvalPlus files share one registration. The family counts exclude the 107 B crossover pairs and G’s 12 Economy pairs. The 12 locked G pairs appear once. H’s 49 validation cases appear in their respective families and in separate tables below.

## Quality

Paired values show **native / Lane**. Coverage counts task IDs with at least one recorded build against the source population. The denominators for engineering and LiveCodeBench are the local task set and the test6 shard respectively. Functional means the edits stayed in scope and passed the checks. Acceptance also requires a completed build and any required independent review. Aider alone allowed one correction after failed checks. Its final score uses the last attempt.

| Family | Attempted / total | First functional | First accepted | Final functional | Final accepted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original engineering | 128/128 | 126 / 126 | 125 / 125 | 126 / 126 | 125 / 125 |
| HumanEval+ v0.1.10 | 164/164 | 155 / 156 | 155 / 156 | 155 / 156 | 155 / 156 |
| MBPP+ v0.2.0 | 378/378 | 331 / 332 | 331 / 332 | 331 / 332 | 331 / 332 |
| Aider Polyglot | 212/225 | 188 / 185 | 188 / 185 | 198 / 197 | 198 / 197 |
| LiveCodeBench Lite v6 test6 | 170/175 | 167 / 167 | 167 / 167 | 167 / 167 | 167 / 167 |
| SWE-bench Verified | 13/500 | 11 / 11 | 11 / 11 | 11 / 11 | 11 / 11 |
| SWE-bench Multilingual | 13/300 | 9 / 8 | 9 / 8 | 9 / 8 | 9 / 8 |
| SWE-bench Pro public V2 | 11/642 | 11 / 11 | 11 / 11 | 11 / 11 | 11 / 11 |
| Terminal-Bench 4.1.0 | 3/66 | 2 / 1 | 1 / 1 | 2 / 1 | 1 / 1 |
| Terminal-Bench 2.0 | 9/89 | 7 / 7 | 7 / 7 | 7 / 7 | 7 / 7 |

LiveCodeBench coverage is 170/1,055 against the full six-shard v6 release when all registered cases are counted. SWE-bench and Terminal-Bench use selected files and adapted checks. The two Terminal-Bench releases are assigned by source revision. [Sources and methods](sources.md) describe the local graders and exclusions.

## Usage by family

Usage covers both arms of each pair with final outcomes. Total calls include first builds, correction builds and reviews, even if an attempt failed. Elapsed seconds sum attempt time through grading and review, including measured planning. These sums can overlap across tasks and do not measure campaign wall time.

| Family | Calls | Corrections | Reviews | Total tokens | Standard credits | Elapsed s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original engineering | 166 / 166 | 0 / 0 | 38 / 38 | 2,904,914 / 2,919,277 | 613.39 / 621.04 | 2,387.4 / 2,496.2 |
| HumanEval+ v0.1.10 | 167 / 167 | 0 / 0 | 3 / 3 | 2,882,565 / 2,896,555 | 360.12 / 370.82 | 2,069.0 / 2,134.1 |
| MBPP+ v0.2.0 | 378 / 378 | 0 / 0 | 0 / 0 | 6,480,826 / 6,510,689 | 423.47 / 462.43 | 4,843.7 / 4,986.8 |
| Aider Polyglot | 256 / 258 | 24 / 27 | 20 / 19 | 4,864,554 / 4,950,533 | 1,228.04 / 1,276.61 | 9,858.1 / 10,343.9 |
| LiveCodeBench Lite v6 test6 | 177 / 177 | 0 / 0 | 7 / 7 | 3,189,521 / 3,201,673 | 286.81 / 296.34 | 3,815.6 / 3,892.0 |
| SWE-bench Verified | 15 / 15 | 0 / 0 | 2 / 2 | 310,734 / 312,604 | 81.42 / 82.61 | 563.2 / 585.5 |
| SWE-bench Multilingual | 13 / 13 | 0 / 0 | 0 / 0 | 281,801 / 283,253 | 82.76 / 83.54 | 792.1 / 815.8 |
| SWE-bench Pro public V2 | 13 / 13 | 0 / 0 | 2 / 2 | 252,745 / 254,275 | 62.21 / 63.13 | 381.9 / 399.8 |
| Terminal-Bench 4.1.0 | 4 / 3 | 0 / 0 | 1 / 0 | 115,100 / 96,665 | 43.18 / 42.27 | 560.3 / 642.1 |
| Terminal-Bench 2.0 | 11 / 11 | 0 / 0 | 2 / 2 | n/a | n/a | 554.1 / 564.7 |

Both arms timed out at the 240-second solver limit on the same Terminal-Bench 2.0 Scheme task. Both failures and their measured times remain in the results. Neither call returned final token counts. **n/a** marks unavailable totals.

**Terminal-Bench 2.0** has complete usage for 8 of 9 pairs. Those pairs used 195,515 / 196,636 tokens and 48.72 / 46.52 estimated credits.

Standard credits use the 17 December 2026 estimates for the accepted model, at 200 per million uncached input tokens, 10 per million cached input tokens and 1,000 per million output tokens. Reasoning is included in output. These estimates cannot establish actual deductions, subscription use or backend model identity.

## H validation results

H registered 49 previously excluded tasks on ZIP `c469107fbfe5`. The three groups use separate manifests and have no shared task IDs. These were additional validation cases. They do not enlarge the held-out samples.

H admitted 21 of 22 excluded C++ Aider tasks and 20 of 32 across Go, Rust, JavaScript and Python. Adapted comparators admitted eight of 13 earlier LiveCodeBench exclusions. Thirteen Aider and five test6 cases remain excluded.

| Group | Attempted / plan | First functional | First accepted | Final functional | Final accepted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Aider C++ | 21/21 | 20 / 21 | 20 / 21 | 21 / 21 | 21 / 21 |
| Aider other languages | 20/20 | 17 / 16 | 17 / 16 | 18 / 18 | 18 / 18 |
| LiveCodeBench | 8/8 | 7 / 7 | 7 / 7 | 7 / 7 | 7 / 7 |

| Group | Calls | Corrections | Reviews | Total tokens | Standard credits | Elapsed s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Aider C++ | 24 / 23 | 1 / 0 | 2 / 2 | 449,271 / 434,781 | 107.99 / 109.53 | 878.0 / 906.0 |
| Aider other languages | 26 / 27 | 3 / 4 | 3 / 3 | 505,309 / 528,085 | 128.70 / 136.47 | 1,159.3 / 1,261.2 |
| LiveCodeBench | 8 / 8 | 0 / 0 | 0 / 0 | 144,156 / 144,771 | 9.59 / 9.81 | 147.5 / 152.4 |

Changes are Lane minus native. Quality is in percentage points (pp) and resource changes are percentages of native totals. Brackets give 95% paired task-bootstrap intervals from 2,000 draws with seed 20261217. The samples are small. Identical paired outcomes can yield a zero-width interval without establishing equivalence.

| Group | Functional pp | Accepted pp | Tokens % | Credits % | Elapsed % |
| --- | ---: | ---: | ---: | ---: | ---: |
| Aider C++ | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | −3.23 [−10.84, +1.30] | +1.42 [−6.56, +9.66] | +3.18 [−6.60, +13.93] |
| Aider other languages | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | +4.51 [−8.15, +19.69] | +6.03 [−10.00, +24.70] | +8.79 [−7.38, +30.40] |
| LiveCodeBench | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | +0.43 [−0.04, +0.87] | +2.33 [−4.84, +8.26] | +3.25 [−10.82, +17.70] |

The H manifest SHA-256 prefixes are Aider C++ `828a21a4c97e`, Aider other languages `76b827b6baf2`, LiveCodeBench `6f87d5b01c60`.

## Interpretation

The family counts keep all 99 C cases. The primary C confirmation excludes five engineering tasks with prior interactive exposure, leaving 94 pairs. F reserved 16 engineering and 20 Aider cases. G added 12 new engineering cases. A held-out label describes the local split. Public tasks can have prior exposure.

Aider uses language-specific IDs. D reserved 31 replay cases. Twelve H IDs share 11 exercise names with earlier held-out cases in other languages, and the C++ robot-name exercise has historical exposure. The F Aider times include a resource pause before a native review resumed on its original patch.

Across the selected records, no separate review call followed any of the 51 recorded correction builds. These checks cannot rule out undetected regressions.
