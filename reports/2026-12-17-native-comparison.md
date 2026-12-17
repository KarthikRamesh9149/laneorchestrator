# LaneOrchestrator and native Codex on GPT-6.3 Astra

17 December 2026 · Local experiments · [All 156 attempts](2026-12-17-native-comparison.csv)

**The strongest result came from routing once and giving a specialist a short, scoped assignment.** Across three package changes at five thinking levels, both workflows passed all 495 checks. LaneOrchestrator used 38.3% fewer reported tokens, 24.4% fewer estimated standard credits and 29.8% less worker time. Repeating the entire skill inside every worker had increased all three totals in an earlier experiment.

The fresh public sample was a harder test. Each workflow solved seven of eight new exercises on the first attempt and made the same error on the eighth. The skill used 17.2% fewer tokens, 14.2% fewer estimated credits and 16.0% less worker time on those eight attempts, including the failure.

## Results

Values run from native Codex to LaneOrchestrator. Each row compares the same tasks and settings. A negative change means a smaller total for LaneOrchestrator. Each workflow achieved the quality score shown.

| Comparison | Verified per side | Reported tokens | Estimated standard credits | Summed seconds |
| --- | ---: | ---: | ---: | ---: |
| One owner, Max, eight package changes twice | 16/16 | 2,515,911 → 1,593,245 (−36.7%) | 142.67 → 128.50 (−9.9%) | 1,254.0 → 1,074.1 (−14.3%) |
| Specialist, three changes at five levels | 15/15 | 3,025,320 → 1,865,712 (−38.3%) | 61.49 → 46.51 (−24.4%) | 601.5 → 422.1 (−29.8%) |
| Public exercises, first attempts | 15/16 | 2,314,687 → 1,855,699 (−19.8%) | 41.97 → 34.67 (−17.4%) | 441.2 → 355.0 (−19.5%) |
| Same public exercises including one correction each | 16/16 | 2,504,061 → 2,007,837 (−19.8%) | 44.87 → 37.16 (−17.2%) | 466.7 → 374.7 (−19.7%) |

The last row includes the previous row and one additional attempt per workflow. Keep these studies separate. They have different execution contexts and some reuse the same tasks.

**What this measures.** Quality means passing the external functional checks within the authorised file scope. The experiments hold model and effort fixed within pairs. They measure execution efficiency. They cannot establish that automatic model selection, untested behaviours, maintainability or large multi-agent projects improve.

**Timing boundary.** Owner time covers the entire App Server turn, including tool calls and routing. Worker time covers the Desktop subagent turn plus separately measured local planning, reservation, settlement and outcome processing for the routed arm. Parent chat, preparing the experiment, waiting to launch workers and external grading are excluded. Some workers ran concurrently. Summed worker time measures individual task durations and cannot predict wall time for a parallel project.

## Thinking levels and task ownership

Each pair tackled a case-insensitive CSV export fix, an opt-in duplicate-key policy spanning two Python files, or an opt-in JavaScript duration formatter for weeks. Both sides used the same language specialist profile in fresh workspaces. Each workflow passed 99 primary checks per level and 8,060 supplementary cases across levels. Supplementary cases exercise the same patches.

| GPT-6.3 Astra effort | Reported tokens | Estimated standard credits | Seconds | Change in estimated credits |
| --- | ---: | ---: | ---: | ---: |
| Low | 496,245 → 391,308 | 8.985 → 8.259 | 80.5 → 68.7 | −8.1% |
| Medium | 661,453 → 392,983 | 11.761 → 8.654 | 115.4 → 73.8 | −26.4% |
| High | 634,073 → 360,433 | 13.113 → 9.620 | 130.5 → 86.5 | −26.6% |
| Extra high | 592,029 → 357,208 | 13.208 → 9.416 | 132.0 → 92.8 | −28.7% |
| Max | 641,520 → 363,780 | 14.422 → 10.558 | 143.0 → 100.3 | −26.8% |

Estimated credits fell in 15 of 15 specialist pairs. Reported tokens and elapsed time each fell in 14 of 15. Low had the smallest estimated credit total and time here. Three bounded tasks per level give little information about difficult debugging or design.

The coordinator called the v3 planner and reserved one worker before dispatch. The worker received the task, allowed paths, checks and a short instruction to batch relevant reads, then apply the edit and verify it in sequence. Workers could expand their checks or flag changes in scope. Each reservation allowed one call and zero retries. External grading and the changed-file check fed the outcome record. Preserving independent review for consequential work remains a separate requirement.

## Public tasks

These are local Python subsets of [OpenAI HumanEval](https://github.com/openai/human-eval/tree/b9453e8f1865df0a0057a1383767caa400acfbcf) and [Aider Polyglot](https://github.com/Aider-AI/polyglot-benchmark/tree/7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f). The experiment used the upstream exercises with a custom Codex harness. The results are outside the [Aider leaderboard protocol](https://aider.chat/2024/12/21/polyglot.html). Prior model exposure to these public exercises is possible.

| First attempts | Solved per side | Checks per side | Tokens | Estimated credits | Worker time |
| --- | ---: | ---: | ---: | ---: | ---: |
| HumanEval | 8/8 | 8/8 checkers | −17.2% | −14.2% | −8.5% |
| Aider Polyglot | 7/8 | 119/121 tests | −22.2% | −19.6% | −26.3% |
| Eight reused during tuning | 8/8 | 44/44 | −22.2% | −20.1% | −22.7% |
| Eight held back from tuning | 7/8 | 83/85 | −17.2% | −14.2% | −16.0% |

The first two rows group by source. The next two group the same 16 tasks by prior use. LaneOrchestrator used fewer tokens on 10/16, fewer estimated credits on 11/16 and less time on 14/16. High accounted for eight of the eleven estimated credit wins. Each public task ran at only one level, so difficulty and effort are confounded.

- Sort each suite separately by ascending SHA-256 of the UTF-8 string `lane-2026-12-17:` followed by the full HumanEval task ID or Aider Python practice directory name. In each block of four, the first two used Medium and the next two High. Each pair used matching settings and a fresh Python specialist.
- The first four per suite were HumanEval 93, 140, 147, 145 and two-bucket, robot-name, pov, transpose. After the first pilot, the same eight ran again with the revised brief and the two arms launched in reverse order. The next four per suite were HumanEval 63, 128, 135, 40 and wordy, connect, pig-latin, list-ops. They were first tried after the brief changed.
- Preserve the HumanEval prompt and append the solution. For Aider, use the starter file and the supplied instructions plus any appended instructions. Keep the original checkers and unittest files outside the workers' workspaces. Verify their hashes before running them in a separate sandbox with file writes and networking disabled.
- Both first submissions for list-ops reversed the arguments passed to the right-fold callback. Both failed the same two tests. Each received the same failing example in a new turn with its own prior code. Both then passed 24/24. The correction cost 189,374 → 152,138 tokens and 25.4 → 19.6 seconds. First-attempt results retain the failures.

## Owner turns and earlier losses

On App Server 0.178.0-alpha.5, the eight changes covered CPython CSV and text wrapping, python-dotenv, packaging, Click, npm ini, iniconfig and ms. One owner worked at Max. Native Codex had the skill disabled. Its paired run explicitly invoked the installed skill. Both used matching tool settings and fresh copies of the same starter. At `962f28e`, both orders combined yielded 434/434 primary checks and 8,248 supplementary cases per workflow. Estimated credits fell in 12/16 pairs. The INI alignment task took 32.9% longer across repeats.

| Earlier configuration | Verified per side | Tokens | Estimated credits | Time |
| --- | ---: | ---: | ---: | ---: |
| Four owner tasks, brief decision only, `b3405c0` | 4/4 | −25.6% | +6.7% | +30.3% |
| Full skill in each worker, six levels, `962f28e` | 18/18 | +16.9% | +9.6% | +14.7% |
| First specialist brief, eight public tasks, `50b53b5` | 8/8 | +10.4% | +4.7% | +0.9% |

The earlier worker comparison used generic agents. Desktop accepted Ultra in that series. Across its three Ultra pairs, reported tokens fell 2.0%, estimated credits rose 1.5% and time fell 0.8%. Routing v3 treats Ultra as a coordination mode, so the specialist study at `9ff9e12` covered Low through Max. The worker profile, protocol and prompts changed between studies. Only compare each version against its own control.

## Accounting and audit

Use the final cumulative token counter for each turn. Reported tokens equal uncached input plus cached input plus output. Reasoning is included in output. The [OpenAI standard rates](https://developers.openai.com/codex/pricing/) used here are 200, 10 and 1,000 credits per million of those respective categories. Estimated standard credits apply these rates uniformly. The account meter includes other activity and did not expose an attributable per-task charge. Actual weekly quota savings and monetary cost are unknown.

Caching matters. Across the 15 specialist pairs, both arms began with 550,605 cached tokens in aggregate. Subsequent context reuse differed. Total uncached input rose from 66,541 to 72,529, while cached input fell from 2,939,998 to 1,778,972 and output fell from 18,781 to 14,211. The relative reduction in reported tokens therefore exceeds the estimated credit reduction.

In the CSV, pair rows by `study`, `task` and `effort`. Sum each metric by arm before computing the percentage change against native. Combine `owner-candidate` with `owner-reverse` for the owner result. Use `specialist` for the five-level comparison. Combine `public-repeat` with `public-fresh` for first submissions and add `correction` only for the total cost of completion. For final quality replace the failed patch with its corrected outcome. The other rows preserve the pilots. The revision identifies the skill used for each pair.

The CSV contains counters and patch digests. Private sessions, code solutions and account details stay outside this repository. The results are a local diagnostic with small samples and no independent model attestation. The [six-pair protocol](../docs/workflow-benchmark.md) has separate blind judging requirements.
