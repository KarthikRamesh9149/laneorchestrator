# Candidate I interactive results

Native passed **6/6** external grades and **6/6** workflow checks. Lane passed **6/6** grades and **6/6** workflow checks. Lane used 6 routing commands and received 6 direct responses. Native used 0 routing commands.

Lane's total process time was **9.62% higher** than native's.
Its total token count was 6.20% lower and its standard-rate credit equivalent was 24.51% higher. The latter was lower on 2 of six tasks.

| Measure | Native | Lane | Change from native |
| --- | ---: | ---: | ---: |
| Input tokens | 242,723 | 225,286 | 7.18% lower |
| Cached subset of input | 191,332 | 156,712 | 18.09% lower |
| Output tokens | 8,079 | 9,957 | 23.25% higher |
| Reasoning subset of output | 442 | 596 | 34.84% higher |
| Total tokens | 250,802 | 235,243 | 6.20% lower |
| Uncached input plus output | 59,470 | 78,531 | 32.05% higher |
| Standard-rate credit equivalent | 20.27052 | 25.23892 | 24.51% higher |
| Active turn seconds | 217.31987 | 239.20507 | 10.07% higher |
| Process seconds | 231.15943 | 253.39440 | 9.62% higher |
| Grading seconds within process | 2.16940 | 2.21040 | 1.89% higher |

Process totals include admission, the active turn and the first independent grade. Up to 2 sessions ran concurrently over 262.56 elapsed seconds. Lane's process time was 13.00% higher where Lane ran first and 6.15% higher where native ran first.

All 12 usage records reconciled. The host returned 0 per-thread credit estimates. The [recorded standard rates](https://learn.chatgpt.com/docs/pricing#token-rates) apply 200, 10 and 1,000 credits per million uncached input, cached input and output tokens respectively. Actual charges are unknown. Cache reuse and task mix can change this estimate.

## Scope and controls

Six new first-party Python edits ran once per arm in fresh, locked GPT-6.3 Astra High sessions. The host accepted the requested model and effort. No independent service-side attestation was available. Each pair shared the task, Git tree, scope and graders. Both arms used the same restricted macOS sandbox with one owner, no network access or delegation. Only Lane received a typed invocation and read-only access to the verified archive. Essential ran with Auto priority. This study covers explicit activation for direct edits. Automatic discovery, requested reviews and cross-platform catalogue access remain outside its scope.

All six starters and six single-file regressions failed as intended. All six references passed. Fresh isolated containers reproduced 12 grades. Strict credit also required the intended route count, correct activation, reconciled usage and no host errors or refused requests.

Native and Lane issued 12 and 15 shell commands, with 0 and 2 nonzero exits respectively. The command records show 6 and 8 scoped diff commands and 6 and 8 focused Python checks. Lane recorded 0 explicit guide reads and 0 configuration refusals. The host emitted 12 warnings about experimental skill isolation and 0 other warnings. No model turn was retried.

Commit ba938bb7575cc876770bd0f8e0c42bd2b7605db1

Archive SHA-256 d42e43a4f9087e73c6169546d699302211923629c018e9f8ce78fd59dfb64590

Manifest SHA-256 e702bac8079656d70d3b7275c15666ab63a9a9656d2434d6e347764de7221a58

The [paired CSV](interactive/release-i-safe.csv) and [summary](interactive/release-i-safe.json) exclude private prompts, local paths, identifiers for individual sessions and account metadata. All earlier trials remain separate.

[Per-session counters](interactive/release-i-actors.csv) give the inputs to the paired comparisons. The command count excludes separate file-change events. The service did not independently confirm runtime settings or charges.
