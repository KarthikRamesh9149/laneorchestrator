# Three ways to measure coordination

We tested the [v0.6.3 plugin](https://github.com/KarthikRamesh9149/laneorchestrator/releases/tag/v0.6.3) at `b7a2733`, its source client on the same tree and the controller on public exercises. Each comparison answers a different question. The numbers below include unsuccessful work. Keep the studies separate.

## Does attaching the skill help an owner?

Eight new one-file JavaScript tasks, four attempts per task. The two matched pairs changed only the attachment of the installed skill. Every submission passed the visible and private suites, scope checks and the workflow requirements on its first attempt.

| [Installed skill study](installed.csv) | Verified | Tokens | Estimated credits | Seconds |
| --- | ---: | ---: | ---: | ---: |
| N · Native Astra High | 8/8 | 562,284 | 21.6604 | 288.01 |
| S · Skill on Astra High | 8/8 | 380,451 | 21.4095 | 270.21 |
| T · Native Terra Medium | 8/8 | 416,580 | 2.3196 | 235.85 |
| L · Skill on Terra Medium | 8/8 | 375,497 | 2.3990 | 225.35 |

With GPT-6.3 Astra High the skill used 32.34% fewer tokens, 1.16% fewer estimated credits and 6.18% less process time. It used fewer tokens on all eight projects. Cache reuse explains most of the gap. The skill avoided 185,114 cached inputs while adding 2,101 fresh inputs and 1,180 outputs. The longest skill run took 53.34 seconds, against 43.39 for native.

At GPT-6.1 Terra Medium, tokens fell 9.86% and time fell 4.45% while estimated credits rose 3.42%. For both settings, the paired 95% intervals include an increase in estimated credits and time. Five nonzero shell exits across the 32 runs remain in the totals. Each task allowed a single submission, including any in-turn repairs.

## What if an editor already has the source?

A separate client study used twelve new JavaScript projects. Six required one file. Six required a shared contract. A local host chose a single worker before launching it. There was no parent model or installed skill in any arm. The worker received the same tools, task boundaries, tests and independent grades. The host timed preparation, policy, tool work, grading and settlement. The policy received a trusted classification of the work.

| [Editor study](editor.csv) | Verified | Tokens | Estimated credits | Seconds |
| --- | ---: | ---: | ---: | ---: |
| N · Native Astra High, source discovered | 12/12 | 831,408 | 35.4424 | 447.66 |
| P · Native Astra High, source supplied | 12/12 | 803,825 | 31.1720 | 442.85 |
| B · Scoped handoff, same source supplied | 12/12 | 386,733 | 15.3998 | 371.65 |

Against P, B used 51.89% fewer tokens, 50.60% fewer estimated credits and 16.08% less time. All first submissions passed. The paired 95% intervals for reductions were 40.54–61.80%, 24.75–73.42% and 6.88–24.78%. We resampled complete projects 20,000 times. Each interval covers a single metric within this task mix.

The host allowed a switch to Terra Medium on the six self-contained edits. On the other six, both arms kept Astra High. Estimated credits fell by 88.97% on the first group and 12.34% on the second. The comparison cannot separate the effects of model choice and instructions. The source formatter in this trial came from the source archive. The plugin only gained an [opt-in host API](../../docs/host-adapter.md#keep-one-approved-file-with-the-current-owner) in v0.6.4.

## Does the same result hold on public exercises?

[The LiveCodeBench study](livecodebench/README.md) used 47 additional Python problems and four arms. All 47 passed for both Astra High arms. Lane used 0.67% more tokens and 0.18% more time per verified result. Economy cut estimated credits by 84.59% versus native Astra High but missed one problem. Native at Economy's settings passed 44/47. No comparison met all three resource targets and the quality condition.

## Check the evidence

We used Codex CLI 0.178.0-alpha.5. The host acknowledged the requested settings. The serving backend, provider charges and weekly allowance impact remain unknown. The standard estimates use the [rate table](https://learn.chatgpt.com/docs/pricing#token-rates) recorded on 17 December 2026. At those rates, one million fresh input, cached input and output tokens were respectively 200, 10 and 1,000 for Astra, 50, 2.5 and 250 for Sol, and 25, 1.25 and 125 for Terra. Cached input is part of input. Reasoning is part of output.

The project CSVs use local IDs. Paired trials used the same starter tree and external tests with order balanced across tasks. Seconds sum individual process durations, so concurrent projects can overlap. The JavaScript studies used fresh task workspaces and isolated Node 24.19.0 grading. The public study used prepared requests without shell access. These checks reproduce measurements from the sanitised rows. They cannot authenticate private host receipts or rerun the private tasks.

From the repository root, run the following offline checks.

```sh
python3 -B -m unittest tests.test_published_evidence.Release063Tests
python3 -IB reports/v0.6.3/livecodebench/verify.py
```
