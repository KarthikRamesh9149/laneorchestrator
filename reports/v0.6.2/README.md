# LaneOrchestrator v0.6.2 comparisons

**Fewer tokens did not consistently mean fewer credits.** On two small sets of JavaScript changes, the installed skill finished sooner in aggregate at GPT-6.3 Astra High. Estimated credits per strict pass rose by 29.15% in Y and 6.31% in F. If cost matters, compare both workflows at your chosen setting and check cache reuse before switching.

[All 110 attempts](attempts.csv) cover five separate studies. The percentage tables compare each trial with its control on the same projects. Resource changes are **per final strict pass**, including the cost of failures and corrections. Negative means lower use. The studies have different tasks, versions and timing boundaries, so there is no pooled score.

<details>
<summary>View totals by study and arm, including unsuccessful calls</summary>

| Study | Arm | Calls | First functional | Final strict | Tokens | Estimated credits | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Y | N | 8 | 8/8 | 8/8 | 552,478 | 18.564420 | 291.174 |
| Y | S | 8 | 8/8 | 8/8 | 334,879 | 23.975950 | 269.248 |
| Y | T | 8 | 8/8 | 8/8 | 444,767 | 2.551220 | 269.344 |
| Y | L | 8 | 8/8 | 8/8 | 385,299 | 2.360229 | 226.475 |
| F | N | 8 | 8/8 | 8/8 | 552,320 | 22.133830 | 289.348 |
| F | S | 8 | 8/8 | 8/8 | 333,786 | 23.531010 | 261.239 |
| F | P | 8 | 8/8 | 8/8 | 504,648 | 18.790160 | 280.525 |
| F | B | 8 | 8/8 | 8/8 | 234,302 | 10.474124 | 235.974 |
| E | N | 8 | 8/8 | 8/8 | 299,417 | 27.942970 | 343.003 |
| E | L | 8 | 8/8 | 7/8 | 182,208 | 26.253750 | 258.182 |
| R | N | 6 | 6/6 | 6/6 | 211,499 | 18.847490 | 215.303 |
| R | P | 6 | 6/6 | 6/6 | 354,192 | 27.285760 | 260.774 |
| R | L | 6 | 6/6 | 6/6 | 226,641 | 21.043190 | 205.804 |
| V | N | 6 | 2/4 | 2/4 | 70,855 | 25.841400 | 350.790 |
| V | L | 6 | 2/4 | 2/4 | 71,653 | 26.221800 | 351.355 |

Credits and seconds are rounded for display. The CSV retains the recorded precision.

</details>

## Coding

| Study | Trial vs control | Strict passes | Tokens | Estimated credits | Seconds |
| --- | --- | --- | ---: | ---: | ---: |
| Y | S vs N | 8/8 vs 8/8 | -39.39% | +29.15% | -7.53% |
| Y | L vs T | 8/8 vs 8/8 | -13.37% | -7.49% | -15.92% |
| F | S vs N | 8/8 vs 8/8 | -39.57% | +6.31% | -9.71% |
| F | B vs P | 8/8 vs 8/8 | -53.57% | -44.26% | -15.88% |

**Y · Ordinary edits.** Each owner found its own files on eight single-file projects. N was native Codex and S explicitly attached the skill, both at GPT-6.3 Astra High. T and L repeated that comparison at GPT-6.1 Terra Medium. The starting settings were selected in advance. No owner delegated.

At Astra High the skill used fewer tokens on all eight projects. Native cached 94.57% of input and the skill cached 80.35%, leaving the skill with 34,531 more fresh input tokens. At Terra Medium the skill used fewer estimated credits on five of eight projects. Changing both workflow and setting (L vs N) gave a much larger estimated reduction of 87.29%. Repricing the same counts at Astra rates gives a 1.71% increase.

**F · Editing and an optional client.** Four changes involved one source file and four involved shared contracts. S and N used the same settings as in Y. P was native Astra High with an approved source snapshot. B used the same sources through a separate local client with one reserved worker. B used authorised Terra Medium on the four single-source changes and retained Astra High on the four shared contracts. Estimated credits changed by -88.95% and +1.62% respectively. The desktop skill alone does not enable this client.

Every coding arm passed both visible and hidden tests on all eight first submissions. Functional credit required an in-scope change. Strict credit also required matching settings, complete usage and workflow checks, a passing test summary and a visible Git diff. Skill turns required one successful guarded direct route. B required a matching reservation, settlement and accepted outcome. F also recorded 80/80 expected grader controls outside the scored attempts.

## Planning

| Study | Trial vs control | Strict passes | Tokens | Estimated credits | Seconds |
| --- | --- | --- | ---: | ---: | ---: |
| E | L vs N | 7/8 vs 8/8 | -30.45% | +7.38% | -13.98% |

**E · Read-only plans.** Native Codex (N) and the attached skill (L) used GPT-6.3 Astra Persistent on four single-file and four cross-component projects. Two independent reviewers accepted all 16 masked replies on content. Strict passes also required unchanged files, matched settings, reconciled usage and successful routing for L.

On E04 the routing marker appeared, but the combined shell command exited 1. The router's own exit status is unknown. All eight L attempts count towards usage. Dividing 26.25375 estimated credits by seven strict passes gives 3.75054 per pass, compared with 27.94297 divided by eight for N, or 3.49287.

The studies set a minimum of 20% lower tokens and estimated credits together, no extra time, no fewer first or strict passes and no critical regression. None of the fixed-setting comparisons of the installed skill against native Codex in Y, F or E met that minimum.

## Earlier studies

These studies used earlier software and do not measure v0.6.2.

| Study | Trial vs control | Strict passes | Tokens | Estimated credits | Seconds |
| --- | --- | --- | ---: | ---: | ---: |
| R | L vs N | 6/6 vs 6/6 | +7.16% | +11.65% | -4.41% |
| R | P vs N | 6/6 vs 6/6 | +67.47% | +44.77% | +21.12% |
| R | L vs P | 6/6 vs 6/6 | -36.01% | -22.88% | -21.08% |
| V | L vs N | 2/4 vs 2/4 | +1.13% | +1.47% | +0.16% |

**R · Planning development.** Six projects compared native Codex (N), the v0.6.1 skill (P) and experimental instructions (L) at Astra Persistent. Two reviewers independently graded the masked replies and agreed on all 18 first passes. Both plugin arms also had to verify routing. The experimental instructions improved on P but used more tokens and estimated credits than N.

**V · Local Aider Polyglot validation.** Native Codex (N) and a worker using v0.6.1 planning, admission and settlement APIs (L) ran at Astra High. Each arm passed both Rust cases and failed both Java cases on first and final submissions. All four corrections count. Each arm therefore divides six calls by two strict completions. Strict credit required all checks in scope and an accepted ledger outcome for L. Four negative controls passed zero checks. Language, run order and correction eligibility coincided. These are local results only.

## Check the numbers

Y used release `1842da2ad559ec03ae85f4e21772666af72ebf48`. F and E used candidate `6dbf35356a2ad277fe111c0050e0003dc2b1ec9b`, which has the same Git tree. All three studies recorded plugin ZIP SHA-256 `76c00c9a076214c0707e84c625085aa499f4f0ef54b4d1c8d0855bfa64420fde`.

From the repository root, run the [offline arithmetic tests](../../tests/test_release_evidence_062.py) with Python 3.9 or later.

```sh
python3 -B -m unittest tests.test_release_evidence_062 -v
```

- Group by study and arm. Each project has one `first` row per arm. A `final` value of 1 marks its last submission. Grade flags use 1 for pass and 0 for fail. Blank cells are unavailable or inapplicable. The CSV retains individual reviewer grades where recorded and labels V projects by run order.
- Add input and output once. Cached input is part of input and reasoning is part of output. The recorded [standard credit rates](https://learn.chatgpt.com/docs/pricing#token-rates) per million fresh input, cached input and output tokens were 200, 10 and 1,000 for Astra High and 25, 1.25 and 125 for Terra Medium. **E and R use hypothetical Astra High rates for Persistent.** Actual charges and weekly allowance effects remain unknown. Host settings do not identify the serving backend.
- Divide each resource total by final strict passes. Compute `100 × (trial per pass / control per pass − 1)` before rounding. A zero denominator is undefined. Seconds sum individual processes, including grading for coding and V. Planning includes preflight and closing and excludes offline review. Concurrent processes can overlap.

The CSV supports arithmetic checks. It cannot independently verify private grades or recreate model replies. One run per project and arm gives little information about repeatability, larger repositories or other settings.
