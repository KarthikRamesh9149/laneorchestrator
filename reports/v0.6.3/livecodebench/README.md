# L5 · LiveCodeBench Lite v6 supplementary Python evaluation

**Complete.** All 188 attempts reached a terminal result. Failures remain in the totals. For tokens, estimated credits and elapsed time per strict pass, respectively, L vs N recorded +0.67% / -5.15% / +0.18% and E vs N recorded +8.96% / -84.59% / -5.95%. E vs M recorded -3.28% / +1.60% / -0.84% at matched settings.

This study evaluates the LaneOrchestrator v0.6.3 controller on 47 additional test5 projects. The design assigns one solver per arm with no shell, retries or repairs. Each arm receives the same starting files, base request and checks for a given project. Lane adds worker guidance. The harness excludes interactive owners, installed skills, parent models, repository discovery and specialist comparisons.

| Arm | Scheduled worker setting | Controller |
| --- | --- | --- |
| N | Astra High | Native baseline |
| L | Astra High | Auto with model and effort locked |
| E | 44 Terra Medium and 3 Sol High | Economy with model and effort adaptation |
| M | Same setting as E on each project | Native matched control |

First functional means a scoped first submission passed every public and private example and the grader exited successfully. Strict acceptance additionally requires a passing independent Astra High review where specified and a positive settlement for L and E. A review runs only after a functional pass on one of the three review-required projects. Each other project uses a single code packet.

## Coverage and results

| Measure | N | L | E | M |
| --- | ---: | ---: | ---: | ---: |
| Completed attempts / scheduled | 47 / 47 | 47 / 47 | 47 / 47 | 47 / 47 |
| Worker processes / reviews | 47 / 3 | 47 / 3 | 47 / 3 | 47 / 3 |
| Functional passes / graded | 47 / 47 | 47 / 47 | 46 / 47 | 44 / 47 |
| Eligible reviews / passes / blocks | 3 / 3 / 0 | 3 / 3 / 0 | 3 / 3 / 0 | 3 / 3 / 0 |
| Strict passes / scheduled | 47 / 47 | 47 / 47 | 46 / 47 | 44 / 47 |
| Public examples | 124 / 124 / 124 | 124 / 124 / 124 | 123 / 124 / 124 | 117 / 124 / 124 |
| Private examples | 1,794 / 1,794 / 1,794 | 1,794 / 1,794 / 1,794 | 1,778 / 1,794 / 1,794 | 1,694 / 1,794 / 1,794 |
| Input tokens | 429,711 | 432,972 | 459,747 | 456,413 |
| Cached subset / calls with cache | 81,024 / 13 | 108,544 / 16 | 279,552 / 39 | 293,888 / 41 |
| Output tokens | 22,628 | 22,407 | 22,628 | 20,642 |
| Reasoning subset / calls reporting it | 10,089 / 50 | 9,999 / 50 | 9,032 / 50 | 7,452 / 50 |
| Reported tokens | 452,339 | 455,379 | 482,375 | 477,055 |
| Estimated credits | 93.17564 | 88.37804 | 14.05229 | 13.23021 |
| All input fresh at each model’s rates | 108.57020 | 109.00140 | 20.69165 | 20.21005 |
| Summed attempt seconds | 749.419 | 750.732 | 689.850 | 665.469 |
| Confirmed / started actors | 50 / 50 | 50 / 50 | 50 / 50 | 50 / 50 |
| Calls with usage / priced | 50 / 50 | 50 / 50 | 50 / 50 | 50 / 50 |

Example counts show passed / reported total / scheduled. Missing counts do not become successful checks.

## Registered comparisons

The first arm is compared with the second. L vs N and E vs N are primary. E vs M holds worker settings fixed. M vs N changes the model on all 47 projects and effort on 44 without Lane. The two latter contrasts are secondary. Worker choice, cache reuse, generation and elapsed time may vary together. The full E vs N difference cannot be assigned to controller guidance alone.

| Pair | Tokens | Est. credits | Seconds | Reviewed losses | Base | Stretch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| L vs N | +0.67% | -5.15% | +0.18% | 0 | no | no |
| E vs N | +8.96% | -84.59% | -5.95% | 0 | no | no |
| E vs M | -3.28% | +1.60% | -0.84% | 0 | no | no |
| M vs N | +12.65% | -84.83% | -5.15% | 0 | no | no |

Base requires at least 20% fewer tokens and estimated credits per strict pass, with no more time per strict pass. Stretch asks for 40%, 50% and 25% reductions respectively. Both columns require no drop in first functional or strict counts. A reviewed loss means only the comparator earned strict acceptance on a project requiring review. The screen also rejects any such loss. These are observed point checks. Binary review outcomes cannot exclude unmeasured critical regressions.

### Quality

| Pair | Outcome | Passes | Wins / losses / ties | Gap (pp) | 95% interval (pp) | Undefined |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| L vs N | First functional | 47 / 47 | 0 / 0 / 47 | +0.00 | +0.00 to +0.00 | 0 |
| L vs N | Strict | 47 / 47 | 0 / 0 / 47 | +0.00 | +0.00 to +0.00 | 0 |
| E vs N | First functional | 46 / 47 | 0 / 1 / 46 | -2.13 | -6.98 to +0.00 | 0 |
| E vs N | Strict | 46 / 47 | 0 / 1 / 46 | -2.13 | -6.98 to +0.00 | 0 |
| E vs M | First functional | 46 / 44 | 2 / 0 / 45 | +4.26 | +0.00 to +10.87 | 0 |
| E vs M | Strict | 46 / 44 | 2 / 0 / 45 | +4.26 | +0.00 to +10.87 | 0 |
| M vs N | First functional | 44 / 47 | 0 / 3 / 44 | -6.38 | -14.29 to +0.00 | 0 |
| M vs N | Strict | 44 / 47 | 0 / 3 / 44 | -6.38 | -14.29 to +0.00 | 0 |

The gap is the difference in pass rates in percentage points. A win means only the first arm passed. A tie includes shared failures. A zero-width interval from observed ties cannot establish equivalence.

### Resource use per strict pass

| Pair | Measure | First | Second | Change | 95% interval | Undefined | Total change | Wins / losses / ties |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| L vs N | Tokens | 9,688.9 | 9,624.2 | +0.67% | +0.33% to +0.99% | 0 | +0.67% | 8 / 39 / 0 |
| L vs N | Est. credits | 1.88038 | 1.98246 | -5.15% | -19.85% to +10.33% | 0 | -5.15% | 22 / 25 / 0 |
| L vs N | Seconds | 15.973 | 15.945 | +0.18% | -4.61% to +5.07% | 0 | +0.18% | 21 / 26 / 0 |
| L vs N | All fresh | 2.31918 | 2.31000 | +0.40% | -1.08% to +1.71% | 0 | +0.40% | 17 / 30 / 0 |
| E vs N | Tokens | 10,486.4 | 9,624.2 | +8.96% | +5.39% to +15.30% | 0 | +6.64% | 1 / 46 / 0 |
| E vs N | Est. credits | 0.30548 | 1.98246 | -84.59% | -92.60% to -76.81% | 0 | -84.92% | 47 / 0 / 0 |
| E vs N | Seconds | 14.997 | 15.945 | -5.95% | -17.43% to +6.89% | 0 | -7.95% | 37 / 10 / 0 |
| E vs N | All fresh | 0.44982 | 2.31000 | -80.53% | -86.76% to -74.47% | 0 | -80.94% | 47 / 0 / 0 |
| E vs M | Tokens | 10,486.4 | 10,842.2 | -3.28% | -10.05% to +1.23% | 0 | +1.12% | 3 / 44 / 0 |
| E vs M | Est. credits | 0.30548 | 0.30069 | +1.60% | -7.92% to +12.90% | 0 | +6.21% | 7 / 40 / 0 |
| E vs M | Seconds | 14.997 | 15.124 | -0.84% | -13.41% to +9.97% | 0 | +3.66% | 14 / 33 / 0 |
| E vs M | All fresh | 0.44982 | 0.45932 | -2.07% | -8.99% to +3.04% | 0 | +2.38% | 6 / 41 / 0 |
| M vs N | Tokens | 10,842.2 | 9,624.2 | +12.65% | +5.68% to +22.69% | 0 | +5.46% | 1 / 46 / 0 |
| M vs N | Est. credits | 0.30069 | 1.98246 | -84.83% | -93.00% to -77.10% | 0 | -85.80% | 47 / 0 / 0 |
| M vs N | Seconds | 15.124 | 15.945 | -5.15% | -17.68% to +8.79% | 0 | -11.20% | 39 / 8 / 0 |
| M vs N | All fresh | 0.45932 | 2.31000 | -80.12% | -86.11% to -74.18% | 0 | -81.39% | 47 / 0 / 0 |

Each per-pass value divides the arm’s total across all attempts, including failures and reviews, by its strict passes. Relative change is 100 × (first / second − 1). Negative means less usage or time. Wins count projects on which the first arm used less of the resource, independent of quality. All fresh reprices every cached input token at the same model’s fresh rate.

The 20,000 paired bootstrap draws each sample 24 whole contests with replacement. Contest numbers follow sorted registration hashes. Python’s Random(173061) draws one randrange(24) per selection. The same selection applies to all arms. Each contest retains every project and its original weight. Intervals use nearest ranks at 2.5% and 97.5% among defined draws. Undefined counts include any draw with no strict passes in either arm for a per-pass measure. Intervals are marginal with no multiple-comparison adjustment. They describe sensitivity to the sampled contests.

### First-pass and worker-only sensitivity

| Pair | Tokens / functional | Est. credits / functional | Seconds / functional | Worker tokens | Worker est. credits | Worker process s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| L vs N | +0.67% | -5.15% | +0.18% | +0.71% | -5.49% | +0.55% |
| E vs N | +8.96% | -84.59% | -5.95% | +6.97% | -90.41% | -10.58% |
| E vs M | -3.28% | +1.60% | -0.84% | +1.16% | +10.18% | +6.04% |
| M vs N | +12.65% | -84.83% | -5.15% | +5.75% | -91.29% | -15.67% |

The first three changes divide full totals by functional passes, retaining review costs. The last three compare worker totals for all scheduled projects before review and grading. These diagnostic views leave the strict-pass thresholds unchanged.

## Nonpasses and unfinished attempts

Every completed nonpass and attempt error appears below. Counts are passed / reported / scheduled. A question mark means the grader supplied no count. Counts cannot identify an algorithmic cause.

| Project | Arm | Position | Outcome | Public | Private | Exit | Settlement |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| 3 | M | 1 | external checks | 0 / 2 / 2 | 4 / 40 / 40 | 1 | none |
| 19 | M | 1 | external checks | 0 / 4 / 4 | 0 / 48 / 48 | 1 | none |
| 35 | E | 2 | external checks | 1 / 2 / 2 | 24 / 40 / 40 | 1 | failed |
| 35 | M | 4 | external checks | 1 / 2 / 2 | 24 / 40 / 40 | 1 | none |

## Execution checks

188 attempts completed, 0 ended in error, 0 were unfinished and 0 were unissued. The records contain 200 actor processes with 200 confirmed, 0 open, 0 failed and 0 without a reservation. The completed run has no open reservations or recorded stop.

200 actor records have complete host checks. The records show 0 requested-setting mismatches, 0 reroutes, 0 tool events, 0 host error events, 0 actor timeouts and 0 grade timeouts. Positive Lane settlements total 47 for L and 46 for E.

The host checks cover the recorded provider, CLI, read-only sandbox, disabled network, instruction source count, accepted settings, completion evidence and final guard. The protocol required a fresh ephemeral thread per actor and disabled tools. Host acceptance and completion without rerouting do not independently identify the runtime model. The private projection also checks unique thread and turn references, sealed inputs, queue order and Lane ledger accounting for completed attempts.

## Model and timing breakdown

| Arm | Role | Setting | Calls | Input | Cached | Output | Reasoning | Tokens | Est. credits | Process s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N | worker | A | 47 | 403,073 | 81,024 | 22,367 | 9,990 | 425,440 | 87.58704 | 666.664 |
| N | review | A | 3 | 26,638 | 0 | 261 | 99 | 26,899 | 5.58860 | 19.435 |
| L | worker | A | 47 | 406,319 | 108,544 | 22,134 | 9,885 | 428,453 | 82.77444 | 670.357 |
| L | review | A | 3 | 26,653 | 0 | 273 | 114 | 26,926 | 5.60360 | 20.657 |
| E | worker | T | 44 | 400,913 | 279,552 | 17,333 | 5,467 | 418,246 | 5.55009 | 483.863 |
| E | worker | S | 3 | 31,794 | 0 | 5,054 | 3,491 | 36,848 | 2.85320 | 112.297 |
| E | review | A | 3 | 27,040 | 0 | 241 | 74 | 27,281 | 5.64900 | 18.596 |
| M | worker | T | 44 | 397,875 | 293,888 | 16,213 | 4,650 | 414,088 | 4.99366 | 462.405 |
| M | worker | S | 3 | 31,587 | 0 | 4,216 | 2,743 | 35,803 | 2.63335 | 99.798 |
| M | review | A | 3 | 26,951 | 0 | 213 | 59 | 27,164 | 5.60320 | 17.547 |

Setting A is GPT-6.3 Astra High, T is GPT-6.1 Terra Medium and S is GPT-6.2 Sol High. The standard credit equivalents per million fresh input / cached input / output tokens are 200 / 10 / 1,000 for A, 25 / 1.25 / 125 for T and 50 / 2.5 / 250 for S. The calculation uses exact quarter-millionths of a credit. Input already includes cached tokens. Output already includes reasoning. Neither subset is added again. The estimates do not measure account debits, subscription usage, weekly limits or money spent.

| Arm | Fresh input | Cached input | Cached share | Estimated cache discount | All fresh |
| --- | ---: | ---: | ---: | ---: | ---: |
| N | 348,687 | 81,024 | 18.86% | 15.39456 | 108.57020 |
| L | 324,428 | 108,544 | 25.07% | 20.62336 | 109.00140 |
| E | 180,195 | 279,552 | 60.81% | 6.63936 | 20.69165 |
| M | 162,525 | 293,888 | 64.39% | 6.97984 | 20.21005 |

### Time and distribution

| Arm | Plan | Prepare | Grade | Processes | Turns | Host | Remainder | Full |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N | 0.000 | 0.015 | 62.528 | 686.099 | 570.599 | 554.448 | 0.777 | 749.419 |
| L | 1.511 | 0.166 | 57.490 | 691.014 | 574.082 | 557.168 | 0.550 | 750.732 |
| E | 1.515 | 0.168 | 73.001 | 614.756 | 495.606 | 479.736 | 0.410 | 689.850 |
| M | 0.000 | 0.016 | 85.029 | 579.751 | 463.849 | 447.874 | 0.673 | 665.469 |

All time values are seconds. Plan covers measured routing and admission. Prepare includes patch handling and worker settlement where applicable. Processes include host setup, turns and teardown. Turns include the service request and wait. Host is the reported turn duration inside that window. Remainder includes other accounting, review setup and harness overhead. Turns and host durations overlap process time. Full runs from solve start through grading, review and final accounting. It excludes dataset preparation, dry controls and reporting. Summed elapsed times across two queues can exceed wall-clock duration.

Each cell below gives total / median / nearest-rank p95 / maximum. Review durations use actual reviews only.

| Measure | N | L | E | M |
| --- | ---: | ---: | ---: | ---: |
| Full attempt | 749.419 / 12.032 / 34.871 / 42.616 | 750.732 / 12.117 / 35.395 / 42.569 | 689.850 / 10.312 / 36.040 / 57.323 | 665.469 / 9.654 / 38.323 / 45.552 |
| Worker process | 666.664 / 11.146 / 30.502 / 40.658 | 670.357 / 11.082 / 34.070 / 34.150 | 596.160 / 9.059 / 34.368 / 49.245 | 562.203 / 8.764 / 30.348 / 38.453 |
| Worker turn | 557.922 / 8.741 / 28.421 / 38.238 | 560.888 / 8.506 / 31.632 / 32.190 | 484.636 / 6.666 / 31.856 / 46.719 | 452.914 / 6.532 / 28.242 / 36.487 |
| Reviewer process | 19.435 / 6.417 / 6.941 / 6.941 | 20.657 / 7.043 / 7.276 / 7.276 | 18.596 / 6.206 / 6.371 / 6.371 | 17.547 / 5.875 / 6.141 / 6.141 |
| Reviewer turn | 12.677 / 4.236 / 4.912 / 4.912 | 13.195 / 4.633 / 4.678 / 4.678 | 10.971 / 3.628 / 4.111 / 4.111 | 10.935 / 3.602 / 3.980 / 3.980 |
| All actor processes | 686.099 / 11.146 / 30.502 / 41.517 | 691.014 / 11.082 / 34.070 / 41.193 | 614.756 / 9.059 / 34.368 / 55.615 | 579.751 / 8.764 / 36.480 / 44.328 |
| Grade | 62.528 / 1.129 / 2.426 / 6.227 | 57.490 / 1.155 / 1.771 / 6.336 | 73.001 / 1.160 / 4.588 / 9.907 | 85.029 / 1.158 / 2.055 / 24.593 |
| Reported tokens | 452,339.0 / 8,961.0 / 17,568.0 / 18,974.0 | 455,379.0 / 9,006.0 / 17,969.0 / 18,920.0 | 482,375.0 / 9,419.0 / 21,101.0 / 21,898.0 | 477,055.0 / 9,342.0 / 20,413.0 / 21,279.0 |
| Estimated credits | 93.17564 / 1.97080 / 3.95760 / 5.09720 | 88.37804 / 1.97100 / 3.69504 / 4.29120 | 14.05229 / 0.09526 / 2.69620 / 3.00130 | 13.23021 / 0.09274 / 2.64850 / 2.84200 |

## Order, difficulty and dependence

Arms ran serially within each project in one of four Williams sequences. The cycle continued across the easy, medium and hard strata with offsets 0, 10 and 26 in manifest order. Odd and even project numbers used separate serial queues. Position summaries are descriptive. Difficulty, machine load, cache reuse and carryover can affect them.

| Arm | Position | Projects | Strict | Cached calls | Cached input | Tokens / project | Est. credits / project | Seconds / project |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N | 1 | 12 | 12 | 2 | 9,984 | 10,616.2 | 2.37830 | 16.996 |
| N | 2 | 12 | 12 | 3 | 16,768 | 9,121.2 | 1.98354 | 17.247 |
| N | 3 | 12 | 12 | 4 | 27,136 | 9,793.3 | 1.98828 | 17.550 |
| N | 4 | 11 | 11 | 4 | 27,136 | 8,906.4 | 1.54311 | 11.628 |
| L | 1 | 12 | 12 | 1 | 6,784 | 9,808.8 | 2.26922 | 16.650 |
| L | 2 | 12 | 12 | 6 | 40,704 | 10,699.4 | 1.92027 | 17.375 |
| L | 3 | 11 | 11 | 4 | 27,136 | 9,008.2 | 1.58987 | 12.010 |
| L | 4 | 12 | 12 | 5 | 33,920 | 9,182.5 | 1.71797 | 17.527 |
| E | 1 | 11 | 11 | 9 | 64,512 | 9,455.2 | 0.12732 | 10.678 |
| E | 2 | 12 | 11 | 10 | 71,680 | 10,563.7 | 0.36332 | 18.546 |
| E | 3 | 12 | 12 | 10 | 71,680 | 9,565.2 | 0.14125 | 13.295 |
| E | 4 | 12 | 12 | 10 | 71,680 | 11,401.8 | 0.54974 | 15.858 |
| M | 1 | 12 | 10 | 11 | 78,848 | 9,467.4 | 0.12178 | 14.235 |
| M | 2 | 11 | 11 | 10 | 71,680 | 9,353.4 | 0.10603 | 9.767 |
| M | 3 | 12 | 12 | 9 | 64,512 | 11,306.8 | 0.55357 | 15.283 |
| M | 4 | 12 | 11 | 11 | 78,848 | 10,406.4 | 0.32997 | 16.985 |

The following subsets overlap. Resource changes use the same per-strict-pass definition as above. The three review-required projects use Sol in E and M. Difficulty, review need and model choice therefore cannot be separated by comparing those projects with the code-only group.

| Subset | Projects | Strict N / L / E / M | Pair | Tokens | Est. credits | Seconds | All fresh |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| Easy | 10 | 10 / 10 / 10 / 10 | L vs N | +0.76% | -4.26% | +1.22% | +0.49% |
| Easy | 10 | 10 / 10 / 10 / 10 | E vs N | +6.11% | -93.66% | -11.79% | -86.84% |
| Easy | 10 | 10 / 10 / 10 / 10 | E vs M | +0.82% | +28.18% | +4.29% | +0.96% |
| Easy | 10 | 10 / 10 / 10 / 10 | M vs N | +5.25% | -95.05% | -15.43% | -86.97% |
| Medium | 16 | 16 / 16 / 16 / 16 | L vs N | +0.48% | -5.56% | -3.21% | -0.57% |
| Medium | 16 | 16 / 16 / 16 / 16 | E vs N | +5.23% | -93.13% | -17.21% | -87.26% |
| Medium | 16 | 16 / 16 / 16 / 16 | E vs M | +0.91% | -5.67% | +3.40% | +1.46% |
| Medium | 16 | 16 / 16 / 16 / 16 | M vs N | +4.28% | -92.72% | -19.93% | -87.44% |
| Hard | 21 | 21 / 21 / 20 / 18 | L vs N | +0.76% | -5.17% | +1.41% | +0.92% |
| Hard | 21 | 21 / 21 / 20 / 18 | E vs N | +13.14% | -77.41% | +1.37% | -74.18% |
| Hard | 21 | 21 / 21 / 20 / 18 | E vs M | -8.78% | -3.73% | -6.70% | -7.38% |
| Hard | 21 | 21 / 21 / 20 / 18 | M vs N | +24.02% | -76.54% | +8.65% | -72.12% |
| atcoder | 18 | 18 / 18 / 17 / 15 | L vs N | +1.03% | +7.58% | +1.54% | +1.93% |
| atcoder | 18 | 18 / 18 / 17 / 15 | E vs N | +13.16% | -84.99% | -2.38% | -80.75% |
| atcoder | 18 | 18 / 18 / 17 / 15 | E vs M | -10.83% | -10.09% | -16.02% | -10.68% |
| atcoder | 18 | 18 / 18 / 17 / 15 | M vs N | +26.91% | -83.31% | +16.24% | -78.45% |
| leetcode | 29 | 29 / 29 / 29 / 29 | L vs N | +0.45% | -13.17% | -0.93% | -0.61% |
| leetcode | 29 | 29 / 29 / 29 / 29 | E vs N | +6.49% | -84.35% | -8.07% | -80.36% |
| leetcode | 29 | 29 / 29 / 29 / 29 | E vs M | +1.15% | +8.85% | +11.77% | +3.10% |
| leetcode | 29 | 29 / 29 / 29 / 29 | M vs N | +5.28% | -85.62% | -17.75% | -80.95% |
| Code only | 44 | 44 / 44 / 43 / 41 | L vs N | +0.64% | -4.80% | -1.09% | +0.11% |
| Code only | 44 | 44 / 44 / 43 / 41 | E vs N | +7.74% | -92.90% | -14.46% | -86.92% |
| Code only | 44 | 44 / 44 / 43 / 41 | E vs M | -3.69% | +5.97% | -2.84% | -2.93% |
| Code only | 44 | 44 / 44 / 43 / 41 | M vs N | +11.87% | -93.30% | -11.97% | -86.52% |
| Review required | 3 | 3 / 3 / 3 / 3 | L vs N | +0.91% | -7.28% | +9.89% | +2.46% |
| Review required | 3 | 3 / 3 / 3 / 3 | E vs N | +16.38% | -35.73% | +56.84% | -35.73% |
| Review required | 3 | 3 / 3 / 3 / 3 | E vs M | +1.85% | +3.23% | +11.53% | +3.23% |
| Review required | 3 | 3 / 3 / 3 / 3 | M vs N | +14.27% | -37.74% | +40.63% | -37.74% |
| Queue 1 | 24 | 24 / 24 / 23 / 21 | L vs N | +0.91% | -7.83% | +3.61% | +1.51% |
| Queue 1 | 24 | 24 / 24 / 23 / 21 | E vs N | +12.18% | -79.00% | -0.33% | -74.85% |
| Queue 1 | 24 | 24 / 24 / 23 / 21 | E vs M | -7.52% | -6.76% | -6.01% | -6.09% |
| Queue 1 | 24 | 24 / 24 / 23 / 21 | M vs N | +21.29% | -77.48% | +6.04% | -73.22% |
| Queue 2 | 23 | 23 / 23 / 23 / 23 | L vs N | +0.39% | -1.39% | -4.26% | -0.95% |
| Queue 2 | 23 | 23 / 23 / 23 / 23 | E vs N | +5.61% | -91.97% | -12.42% | -87.06% |
| Queue 2 | 23 | 23 / 23 / 23 / 23 | E vs M | +0.90% | +23.61% | +4.70% | +1.35% |
| Queue 2 | 23 | 23 / 23 / 23 / 23 | M vs N | +4.67% | -93.51% | -16.36% | -87.23% |
| Order NLME | 12 | 12 / 12 / 12 / 12 | L vs N | +0.78% | -19.26% | +2.23% | +1.12% |
| Order NLME | 12 | 12 / 12 / 12 / 12 | E vs N | +7.40% | -76.89% | -6.69% | -72.73% |
| Order NLME | 12 | 12 / 12 / 12 / 12 | E vs M | +0.84% | -0.69% | +3.76% | +1.52% |
| Order NLME | 12 | 12 / 12 / 12 / 12 | M vs N | +6.50% | -76.72% | -10.08% | -73.14% |
| Order LENM | 12 | 12 / 12 / 11 / 11 | L vs N | +0.16% | +14.13% | -5.12% | -1.71% |
| Order LENM | 12 | 12 / 12 / 11 / 11 | E vs N | +17.67% | -80.07% | +15.28% | -77.21% |
| Order LENM | 12 | 12 / 12 / 11 / 11 | E vs M | +1.51% | +10.11% | +9.19% | +3.94% |
| Order LENM | 12 | 12 / 12 / 11 / 11 | M vs N | +15.92% | -81.90% | +5.58% | -78.07% |
| Order MNEL | 12 | 12 / 12 / 12 / 10 | L vs N | +0.67% | -13.39% | +1.62% | +0.27% |
| Order MNEL | 12 | 12 / 12 / 12 / 10 | E vs N | +4.87% | -92.88% | -22.91% | -87.41% |
| Order MNEL | 12 | 12 / 12 / 12 / 10 | E vs M | -15.81% | -3.34% | -22.17% | -15.08% |
| Order MNEL | 12 | 12 / 12 / 12 / 10 | M vs N | +24.56% | -92.63% | -0.96% | -85.18% |
| Order EMLN | 11 | 11 / 11 / 11 / 11 | L vs N | +1.14% | +3.03% | +3.28% | +2.32% |
| Order EMLN | 11 | 11 / 11 / 11 / 11 | E vs N | +6.16% | -91.75% | -8.17% | -86.75% |
| Order EMLN | 11 | 11 / 11 / 11 / 11 | E vs M | +1.09% | +20.07% | +9.33% | +2.23% |
| Order EMLN | 11 | 11 / 11 / 11 / 11 | M vs N | +5.02% | -93.13% | -16.00% | -87.04% |

## Sensitivity checks

For each pair and measure, the largest absolute project difference identifies the outlier. The next column omits that one project. The range omits each contest in turn. The last two columns give the subset size and change for projects both arms passed, then projects with no cache hits in either arm. Selection on outcomes or caching can bias a subset. All registered attempts remain in the main results.

| Pair | Measure | Outlier | Without it | Leave-one-contest-out range | Undefined | Both passed | Neither cached |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| L vs N | Tokens | 45 | +0.61% | +0.61% to +0.78% | 0 | 47 / +0.67% | 21 / +0.69% |
| L vs N | Est. credits | 43 | -6.88% | -8.46% to -2.57% | 0 | 47 / -5.15% | 21 / +0.57% |
| L vs N | Seconds | 10 | +1.37% | -0.71% to +1.64% | 0 | 47 / +0.18% | 21 / -1.26% |
| L vs N | All fresh | 10 | +0.83% | +0.11% to +0.89% | 0 | 47 / +0.40% | 21 / +0.57% |
| E vs N | Tokens | 45 | +8.45% | +6.49% to +9.31% | 0 | 46 / +6.62% | 6 / +12.14% |
| E vs N | Est. credits | 7 | -84.29% | -87.10% to -83.91% | 0 | 46 / -84.69% | 6 / -54.25% |
| E vs N | Seconds | 45 | -9.83% | -9.54% to -4.32% | 0 | 46 / -8.31% | 6 / +30.98% |
| E vs N | All fresh | 7 | -80.31% | -82.44% to -80.00% | 0 | 46 / -80.81% | 6 / -54.25% |
| E vs M | Tokens | 45 | -3.48% | -3.66% to -1.19% | 0 | 44 / +1.06% | 4 / +1.72% |
| E vs M | Est. credits | 14 | +0.25% | -0.07% to +3.78% | 0 | 44 / +6.03% | 4 / +3.17% |
| E vs M | Seconds | 19 | +4.47% | -2.62% to +4.49% | 0 | 44 / +6.51% | 4 / +10.91% |
| E vs M | All fresh | 13 | -2.67% | -2.76% to +0.04% | 0 | 44 / +2.24% | 4 / +3.17% |
| M vs N | Tokens | 45 | +12.36% | +10.29% to +13.33% | 0 | 44 / +5.61% | 5 / +11.98% |
| M vs N | Est. credits | 7 | -84.50% | -87.29% to -83.95% | 0 | 44 / -85.02% | 5 / -48.96% |
| M vs N | Seconds | 45 | -7.83% | -8.79% to -3.15% | 0 | 44 / -12.73% | 5 / +29.07% |
| M vs N | All fresh | 7 | -79.84% | -81.94% to -79.55% | 0 | 44 / -80.90% | 5 / -48.96% |

## Selection and limits

The test5 shard has 167 of the 1,055 Lite v6 rows. Earlier screening set aside 61 rows and rejected 13 more on controls. An earlier study used 34. The other 59 were deferred because their contests were already represented. Of those, eight had unsupported output contracts and four had conflicting expectations. The remaining 47 passed unchanged starter and known-input replay controls. These 94 control runs assess the grading pipeline. They do not count as model attempts.

The 47 projects comprise 18 AtCoder and 29 LeetCode problems, with 10 easy, 16 medium and 21 hard. Their 24 contests include eight with one project, ten with two, five with three and one with four. All were represented in earlier work. Project identities are disjoint from the 204 previously issued projects. No earlier outcomes are pooled. The contest dates span 22 September to 28 December 2024. Prior public exposure is possible. The bounded single-integer adapter, historical sample and external Python grader limit generalisation. This is an adapted evaluation, outside official leaderboard scoring.

## Reproduce the tables

Run `python3 -B verify.py` with `attempts.csv` and `README.md` beside it. Python 3.9 or newer needs no packages or network access. The verifier checks the CSV digest, design, order, counts, settings, review eligibility, grade coverage, timing and arithmetic, then compares the entire regenerated report with this file. Use `--stdout` to print the report. This checks consistency of the redacted evidence. Private prompts, submissions, tests and service receipts are unavailable for independent replay or authentication.

Each CSV row is a scheduled arm. Project and contest numbers are local ordinals. Position runs from one to four. Needs marks required review. Worker and review columns hold process state, chronological start rank, reservation status, requested and accepted settings, host flags, usage, process and turn times. The suffixes `_us` and `_ms` mean microseconds and milliseconds. Grade and review fields are binary where present. Exit is the grader code. Blanks mean unavailable or inapplicable. Settlement applies only to Lane. Comparisons use unrounded totals.

The frozen source revision is `b7a27336df151de92b3fe2900d8c0af83b21c570`. Host CLI version was 0.178.0-alpha.5. The registration was sealed on 17 December 2026 UTC. SHA-256 pins below identify the materials.

| Material | SHA-256 |
| --- | --- |
| Controller archive | `203dc8439d55713916e8ec6c854c2b5797fcb6e4c00c7e5a2a61bdc5148c9253` |
| Eligibility register | `c2bb991382663a6c3d4fa96f4b8f28d29487c2d797a40ad56670ee8cf4f571c2` |
| Screened manifest | `50ba1e849c78d93d46ffc40c900a19f4bc04064399e249c84499fe800f971dca` |
| Execution manifest | `feec5f6dc4f4440ab0a67ddfbfde5d406deaba4f449f210f464ee538e46c77f4` |
| Protocol | `de2e29d599c320d85444b4c96cb1f40be2c745517af25a83d000cc2c3bc0480d` |
| Grader | `e4522795718303bad14c228838a260fba1daf67b207a0cb7e843c1df5e485f7a` |
| Rate snapshot | `1ed4caa2f76d9563b1d4b8f42f01bb621cbddbacfa4b44b69653100224d823f3` |
| Redacted design | `bcfb4d931e7dff573a2cee36781ed7dd7d7b24e14e970c9a638ace02d5699e65` |
| Attempts CSV | `e76e083ca07d554ef0d9e14ca71e86e240bb403e2f25921c2377207914e62c0c` |
| Verifier | `4a15df365e518c399ee0355411b863e31e4d7239b526fd4c8c8b794bfce5e0db` |
