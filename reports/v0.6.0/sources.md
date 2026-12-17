# Benchmark sources and protocol for studies A through H

The programme covers **1,101 distinct tasks** across 973 public IDs and 128 original engineering tasks. Studies A through F covered 1,040 IDs, G added 12 and H registered 49 further validation cases from the earlier exclusions. The counts below describe local coverage. Pooling outcomes would obscure the differences between versions and grading protocols. No scores were submitted to a leaderboard.

[The source map](sources.csv) joins every study row by `task`. A public `upstream_id` identifies the original exercise, problem or issue. For repository tasks, `revision` is the code revision and `dataset_revision` pins the dataset. The two coincide for Terminal-Bench. For other public tasks, `revision` identifies the release or source commit. Original engineering tasks leave the upstream ID blank. Each engineering revision hashes the complete case without its revision field, using SHA-256 over compact, ASCII-escaped JSON with sorted keys.

## Public coverage

The table separates the original validation assignments from H’s supplement. Development, held-out and replay counts are unchanged. A held-out designation describes when a task was set aside in this study. Public availability, shared repositories and possible training exposure limit what can be inferred about novelty.

| Source and pinned version | Development | A–G validation | H validation | Held out | Replay | Included / available |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [HumanEval+ v0.1.10](https://github.com/evalplus/humanevalplus_release/releases/tag/v0.1.10) | 1 | 153 | 0 | 10 | 0 | 164 / 164 |
| [MBPP+ v0.2.0](https://github.com/evalplus/mbppplus_release/releases/tag/v0.2.0) | 1 | 367 | 0 | 10 | 0 | 378 / 378 |
| [LiveCodeBench Lite v6, test6](https://huggingface.co/datasets/livecodebench/code_generation_lite/tree/0fe84c3912ea0c4d4a78037083943e8f0c4dd505) | 1 | 151 | 8 | 10 | 0 | 170 / 175 |
| [Aider Polyglot](https://github.com/Aider-AI/polyglot-benchmark/tree/7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f) | 1 | 107 | 41 | 32 | 31 | 212 / 225 |
| [SWE-bench Verified](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified/blob/78f471bf655a3137b2e8a75af1501690ec009ec3/README.md) | 1 | 8 | 0 | 4 | 0 | 13 / 500 |
| [SWE-bench Multilingual](https://huggingface.co/datasets/SWE-bench/SWE-bench_Multilingual/blob/846e647b9f33c0b51b739d005d13d85493c9af09/README.md) | 1 | 8 | 0 | 4 | 0 | 13 / 300 |
| [SWE-bench Pro public V2](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro/blob/2d52cb3df914a3fcf80c7f66738b3a88ae37fc50/README.md) | 1 | 6 | 0 | 4 | 0 | 11 / 642 |
| [Terminal-Bench 4.1.0](https://github.com/harbor-framework/terminal-bench/releases/tag/v4.1.0) | 1 | 1 | 0 | 1 | 0 | 3 / 66 |
| [Terminal-Bench 2.0](https://github.com/harbor-framework/terminal-bench-2/tree/2fd12b88aafdd04a52c298e3940bcb189f9766d6) | 0 | 5 | 0 | 4 | 0 | 9 / 89 |
| **Distinct public IDs** | **8** | **806** | **49** | **79** | **31** | **973** |

### Function and contest tasks

**EvalPlus.** The original 24 cases per family used separate base and additional input groups with exact return comparisons. That sample excluded special oracles. The 140 remaining HumanEval+ and 354 remaining MBPP+ cases used the released OriginFmt test programs with a local Python wrapper and NumPy 2.2.6. HumanEval IDs 40, 63, 93, 128, 135, 140, 145 and 147 had appeared in an earlier pilot. Only the original 24 HumanEval+ starters added a placeholder exception.

A separate offline comparison covered 1,084 archived first answers. It ran the standalone base programs for all answers, ran OriginFmt for the original 96 answers and reused the 988 matching combined verdicts. These are separate binary checks. Subtraction cannot isolate additional-test failures. The [official evaluator](https://github.com/evalplus/evalplus/tree/26d6d00bb1fd0fa37f39c99d5290da67891d1c5e/evalplus) also uses task-specific comparisons and calibrated timing.

Four combined reference failures stayed in the denominator. HumanEval/32 had a test error. Mbpp/255 exhausted memory, Mbpp/590 showed a numeric mismatch and Mbpp/599 was timing-sensitive. The base reference failed on Mbpp/120. Base assertions for Mbpp/120, 293 and 742 use `math` without importing it. The wrapper preserves the original imports and randomness.

**LiveCodeBench.** The [six-shard v6 release](https://github.com/LiveCodeBench/LiveCodeBench/tree/28fef95ea8c9f7a547c8329f2cd3d32b92c1fa24#dataset-versions) has 1,055 problems. Only the 4 January to 6 April 2025 shard was sampled. The original 24 and E’s 138 further validation tasks cover 100 AtCoder programs and 62 LeetCode functions. Three payloads exceeded the 16 MB decoding limit. Ten problems allowed alternative witnesses, tolerances or letter case that could defeat the fixed comparator. Known input and output replay checked data transport and comparison. It provides no evidence that a solution fits the time limit.

**Aider.** Each ID includes the language and exercise. The first 27 spanned C++, Go, Java, JavaScript, Python and Rust, with passing references and failing starters. The extension added 93 validation cases, 31 replays of previously used exercise names across languages and 20 held-out exercises with disjoint names. Its controls checked that untouched starters failed and declared checks ran. The initial adapters excluded 54 exercises because of missing declarations, incompatible dependencies or test setup, or starters that already passed. The local runners enabled disabled tests where applicable and adapted JavaScript assertions and compiled-language test runners. The [upstream workflow](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/benchmark/README.md) allows different feedback and budgets.

### H validation supplement

H revisited only the 54 excluded Aider exercises and 13 excluded LiveCodeBench problems. The three groups were registered separately with GPT-6.3 Astra High locked for both arms. The protocol retains the existing resource limits and review and correction rules. These validation tasks do not contribute to independent confirmation. Earlier task assignments and graders remain unchanged.

**Aider.** H added 41 exercises across C++ (21), Go (8), Rust (7), JavaScript (4) and Python (1). Forty starters could not reach their tests unaided. Separate deliberately incorrect stubs or setup fixtures let the original checks run. The other starter reached its tests directly. These controls reached all 816 declared checks. They cannot establish how a correct submission would score. Thirteen exercises remain excluded because of incompatible stress tests, missing dependencies, absent grading tests or already-passing starters. Twelve added IDs share an exercise name with a held-out task in another language. The C++ robot-name exercise also has historical exposure.

**LiveCodeBench.** H added eight tasks by changing the comparator while preserving the original inputs and outputs. Three accept case variations, two require numeric tolerances and three permit multiple valid answers. The resulting 170 cases comprise 107 AtCoder programs and 63 LeetCode functions. Of the five remaining exclusions, three exceeded the original decode limit and two had conflicts between the statement and a private example. The new comparisons retained all 18 public and 245 private examples for the eight admitted tasks.

### Repository and terminal tasks

The 49 repository and terminal cases used selected files and checks. All unchanged starters failed. Preparation did not test reference patches. Offline dependencies, storage and ARM64 support limited selection. Several cases share projects. The [official SWE-bench harness](https://www.swebench.com/SWE-bench/guides/evaluation/) uses full repository environments. Here, some tests ran directly or used local substitutes such as recorded DOM operations. Multilingual covers four of nine languages. [Verified has documented test and contamination concerns](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/).

Pro used the public V2 default split only. The [official V2 protocol](https://github.com/scaleapi/SWE-bench_Pro-os/blob/66f92766bba642462d4bbe5479e83f91f9211862/v2/README.md) uses dedicated images and a clean replay of the patch. No private split or HARD-51 evaluation was performed.

Terminal-Bench used file or script outputs and local process checks. The three [4.1.0 tasks](https://github.com/harbor-framework/terminal-bench/tree/4070d6cef56a7d20cb5dc98d5e10ada88a6b9440/tasks) omit the original privileged verifier setup. The storage case omits private property tests, timing gates and repeated trials. For 2.0, one data merger used JSON in place of Parquet. For some tasks the language column identifies the verifier runtime. The output can use a different language.

## Original engineering tasks

[The engineering catalogue](engineering.csv) preserves all 128 original objectives. [The starter projects](starters.json) provide the objective, original file contents and editable path list for each ID. Across the projects, 161 of 192 visible files are editable. `scope` gives editable files out of visible files. Of 128 tasks, 105 allow one file, 13 allow two and 10 allow three. Across 70 categories the set contains 56 Python, 36 JavaScript and 36 TypeScript tasks. The authors assigned 17 easy, 55 medium, 45 hard and 11 extreme labels. They flagged 25 for review before routing. Additional workflow checks can require review.

| IDs | Study use | Count |
| --- | --- | ---: |
| eng-001 to eng-020 | A development | 20 |
| eng-021 to eng-060 | B validation | 40 |
| eng-061 to eng-100 | C held out | 40 |
| eng-101 to eng-116 | F confirmation including six three-module changes | 16 |
| eng-117 to eng-128 | G confirmation with four per difficulty from easy through hard | 12 |

Every starter failed and every author reference passed its checks. F also tested each multi-file repair with one changed module omitted at a time. G tested one deliberately flawed variant per case. These checks establish sensitivity to specific defects. The published starters allow independent attempts with the same visible inputs. External graders, hidden tests and reference implementations remain private, so exact scoring cannot be reproduced from the starters alone.

## Comparison protocol

- Native Codex and LaneOrchestrator received the same objective, visible files and editable paths in fresh threads without tools or test access. Lane added its local routing decision and brief. Interactive use was studied separately. The locked comparison used GPT-6.3 Astra High on both sides.
- The registered targets required at least 20% fewer reported tokens, 15% fewer estimated standard credits, no extra elapsed time, no loss in correctness and no critical regression. Credit estimates cannot establish actual charges. The 95% intervals resample paired tasks.
- Arms ran serially within each pair, with counterbalanced order. The runner accepted only in-scope replacements that passed external grading and any required fresh review. Aider alone allowed one correction after functional failure, without hidden test details. Timeouts remain failures and unavailable usage remains unknown.
- Submitted code ran in fresh, digest-pinned Linux ARM64 containers without network or host mounts. The runner used an unprivileged user, dropped capabilities, read-only root, temporary storage, one CPU, 800 MiB and 104 processes. The turn limit was 240 seconds. From validation, the default interpreted grading limit rose from 30 to 60 seconds. Compiled cases allowed 90 seconds and the Scheme evaluator 2,400. Node ran TypeScript without static checking. Tests and submissions shared the grading container, so deliberate interference cannot be ruled out.
- Eight B validation tasks were reused for exploratory settings comparisons, including adaptive runs with earlier native controls. C’s primary comparison retained 94 of 99 assigned pairs after earlier interactive exposure of eng-064, 066, 071, 090 and 097. F tested 36 fresh pairs after superseding two earlier snapshots before their confirmation calls. G compared locked and adaptive Economy separately on the same 12 new IDs, with a new native control each time. Repeated exposures do not add independent tasks.

## Attribution and reuse

The [HumanEval+ card](https://huggingface.co/datasets/evalplus/humanevalplus) and [MBPP+ card](https://huggingface.co/datasets/evalplus/mbppplus) identify Apache-2.0. [Aider credits Exercism](https://github.com/Aider-AI/polyglot-benchmark#readme), whose six sampled tracks carry MIT notices. [LiveCodeBench code](https://github.com/LiveCodeBench/LiveCodeBench/blob/28fef95ea8c9f7a547c8329f2cd3d32b92c1fa24/LICENSE) has an MIT notice. Its [dataset card](https://huggingface.co/datasets/livecodebench/code_generation_lite) says `cc` and its loader says MIT. Contest redistribution rights remain unclear.

The SWE-bench and Pro harnesses use MIT. The pinned Multilingual card identifies MIT, Verified lists no dataset licence, and Pro refers to the original projects’ terms. Both Terminal-Bench releases carry Apache-2.0 notices. The source map links project notices for all 49 repository and terminal cases. Empty licence cells refer to the family-level notes here. Third-party prompts, source bundles, tests and reference material remain outside this report. Consult the cited sources for applicable terms before reuse.
