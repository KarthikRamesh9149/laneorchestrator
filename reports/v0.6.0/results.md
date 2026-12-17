# LaneOrchestrator v0.6.0 snapshot results for candidates A through G

See [coverage](coverage.md) for the expanded A through H sample. This report preserves the earlier scope and its exclusions.

Evidence through 17 December 2026 at 05:26 UTC · Codex CLI 0.178.0-alpha.5 · Prepared tasks with model tools disabled

**Locked validation missed the efficiency and quality targets.** Native Codex accepted 117 of 121 cases and Lane accepted 114. Lane used 0.057% fewer tokens, with 1.505% more estimated standard credits and 4.872% more elapsed time. The registered targets were at least 20% fewer tokens, 15% fewer standard credits, no extra elapsed time, no quality loss and no critical regression. The separate 10% time diagnostic allowed more overhead than the speed target.

Native Codex received a concrete objective, starter files, permitted edits and a verification contract. Both arms used fresh threads and the same external checks. The adapter computed common risk flags for both. Lane also received route guidance. Its elapsed time includes planning. The comparison measures this added workflow on prepared snapshots. It cannot establish the effect of installing the skill, discovering a task, exploring a repository or coordinating a live team.

**Fresh C confirmation.** Both arms passed functional checks on 85 of 94 paired cases. Native earned 84 acceptances and Lane earned 85. One native review block explains the difference. A review block records a decision and does not independently establish a defect.

**G · Locked.** Native earned 12 acceptances and Lane earned 12 in 12 paired cases. Lane’s changes were +0.88% for tokens, +2.83% for estimated credits, +12.32% for elapsed time and +12.47% for process time. Lane’s completed first builds used 12× Astra 6.3 High.

**G · Economy.** Native earned 12 acceptances and Lane earned 12 in 12 paired cases. Lane’s changes were +2.46% for tokens, −79.69% for estimated credits, −29.46% for elapsed time and −30.11% for process time. Lane’s completed first builds used 11× Terra 6.1 Medium, 1× Sol 6.2 High.

## How to read the comparisons

Each cell gives **native / Lane** unless labelled otherwise. Functional success requires in-scope edits and passing checks. Acceptance also needs a completed build and any required approval from a separate review thread. Each Aider arm could try one correction after failed checks. Final outcomes use the last attempt. Final usage includes both attempts and all reviews. Other families have a single attempt. A terminal pair has a recorded outcome for both arms, including errors. A missing arm removes the pair from that view only. **n/a** means unavailable, never zero.

A through G identify different frozen ZIPs. The main locked comparisons use GPT-6.3 Astra High in both arms with Lane in Auto. The separate G Economy comparison can change Lane’s model and effort. Fresh C excludes five engineering cases used in an earlier interactive study (064, 066, 071, 090 and 097). All assigned C restores them. Both views describe the same manifest. G uses 12 further engineering cases twice, each time with a new native control. Its two contrasts share case IDs and stay separate from F and from each other.

## Quality by study

A single **Pairs** count means all planned pairs have first and final outcomes. Otherwise it shows first / final / planned. The last column counts cases where only native or only Lane earned final acceptance. Each acceptance rate uses its final pairs.

| Study | Pairs | First functional | First accepted | Final functional | Final accepted | Accepted % | Only N / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Development | 28 | 28 / 27 | 27 / 27 | 28 / 27 | 27 / 27 | 96.4% / 96.4% | 0 / 0 |
| B · Validation | 121 | 116 / 115 | 116 / 114 | 117 / 115 | 117 / 114 | 96.7% / 94.2% | 3 / 0 |
| C · Fresh | 94 | 85 / 85 | 84 / 85 | 85 / 85 | 84 / 85 | 89.4% / 90.4% | 0 / 1 |
| C · All assigned | 99 | 90 / 90 | 89 / 90 | 90 / 90 | 89 / 90 | 89.9% / 90.9% | 0 / 1 |
| B · EvalPlus extension | 494 | 438 / 441 | 438 / 441 | 438 / 441 | 438 / 441 | 88.7% / 89.3% | 1 / 4 |
| D · Aider validation | 93 | 80 / 77 | 80 / 77 | 86 / 86 | 86 / 86 | 92.5% / 92.5% | 0 / 0 |
| D · Aider replay | 31 | 29 / 29 | 29 / 29 | 30 / 30 | 30 / 30 | 96.8% / 96.8% | 0 / 0 |
| E · LiveCodeBench | 138 | 136 / 136 | 136 / 136 | 136 / 136 | 136 / 136 | 98.6% / 98.6% | 0 / 0 |
| F · Engineering | 16 | 16 / 16 | 16 / 16 | 16 / 16 | 16 / 16 | 100.0% / 100.0% | 0 / 0 |
| F · Aider | 20 | 18 / 17 | 18 / 17 | 18 / 17 | 18 / 17 | 90.0% / 85.0% | 1 / 0 |
| G · Locked | 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 100.0% / 100.0% | 0 / 0 |
| G · Economy | 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 100.0% / 100.0% | 0 / 0 |

## Usage and latency

Token totals include all input and output. Standard credits use the accepted model’s frozen 17 December 2026 rates and reported cache hits. The uncached column prices the same input with no discount. Neither estimate establishes charges or subscription usage. Each cell covers the final paired sample for its row.

| Study | Tokens | Standard credits | Elapsed s | Credits if uncached |
| --- | ---: | ---: | ---: | ---: |
| A · Development | 628,798 / 608,131 | 144.15 / 136.76 | 681.3 / 679.0 | 144.15 / 139.60 |
| B · Validation | 2,574,788 / 2,573,323 | 574.85 / 583.50 | 3,015.4 / 3,162.3 | 597.62 / 603.42 |
| C · Fresh | n/a | n/a | 2,750.9 / 2,863.6 | n/a |
| C · All assigned | n/a | n/a | 2,810.4 / 2,923.3 | n/a |
| B · EvalPlus extension | 8,533,820 / 8,574,170 | 664.78 / 713.39 | 6,309.3 / 6,498.9 | 1,804.44 / 1,819.59 |
| D · Aider validation | 2,206,808 / 2,283,255 | 583.69 / 616.88 | 4,795.5 / 5,075.6 | 595.07 / 619.73 |
| D · Aider replay | 616,701 / 622,302 | 153.48 / 152.90 | 1,065.9 / 1,187.4 | 156.33 / 159.09 |
| E · LiveCodeBench | 2,605,303 / 2,614,270 | 217.47 / 222.59 | 3,362.9 / 3,399.4 | 604.45 / 606.73 |
| F · Engineering | 401,055 / 405,073 | 86.25 / 89.47 | 477.1 / 532.0 | 94.78 / 98.01 |
| F · Aider | 484,127 / 491,574 | 111.62 / 118.02 | 906.2 / 840.3 | 117.31 / 123.71 |
| G · Locked | 229,501 / 231,521 | 49.38 / 50.78 | 216.4 / 243.1 | 52.23 / 53.63 |
| G · Economy | 231,170 / 236,857 | 51.02 / 10.36 | 249.4 / 175.9 | 53.87 / 10.36 |

### Paired changes and uncertainty

Entries give Lane minus native with a 95% percentile interval in brackets. Quality uses percentage points (pp). Other entries give the percentage change from the native total. Negative resource changes favour Lane. The [offline replay](../../scripts/paired_evidence.py) resamples paired task IDs 2,000 times with seed 20261217. Each row has one pair per task, so equal-task and per-pair estimates coincide. The intervals describe variation among these selected cases. Tied binary outcomes can give a zero-width interval without establishing equivalence. The many comparisons are exploratory.

| Study | Functional pp | Accepted pp | Tokens % | Credits % | Elapsed % |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · Development | −3.57 [−10.71, 0.00] | 0.00 [0.00, 0.00] | −3.29 [−10.09, +0.35] | −5.13 [−11.25, +0.21] | −0.34 [−6.81, +3.94] |
| B · Validation | −1.65 [−4.13, 0.00] | −2.48 [−5.79, 0.00] | −0.06 [−1.56, +0.78] | +1.51 [−2.45, +5.38] | +4.87 [+0.33, +9.42] |
| C · Fresh | 0.00 [0.00, 0.00] | +1.06 [0.00, +3.19] | n/a | n/a | +4.10 [−0.22, +8.48] |
| C · All assigned | 0.00 [0.00, 0.00] | +1.01 [0.00, +3.03] | n/a | n/a | +4.02 [+0.04, +8.40] |
| B · EvalPlus extension | +0.61 [−0.20, +1.62] | +0.61 [−0.20, +1.62] | +0.47 [+0.43, +0.52] | +7.31 [−2.03, +17.29] | +3.00 [+1.15, +4.85] |
| D · Aider validation | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | +3.46 [−0.87, +8.36] | +5.69 [+0.51, +11.61] | +5.84 [−0.16, +12.80] |
| D · Aider replay | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | +0.91 [+0.28, +1.63] | −0.38 [−8.57, +6.81] | +11.40 [+1.54, +22.38] |
| E · LiveCodeBench | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | +0.34 [+0.13, +0.55] | +2.36 [−6.67, +11.63] | +1.09 [−3.32, +5.80] |
| F · Engineering | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | +1.00 [+0.28, +1.98] | +3.74 [−9.41, +17.31] | +11.50 [−2.27, +26.38] |
| F · Aider | −5.00 [−15.00, 0.00] | −5.00 [−15.00, 0.00] | +1.54 [+0.30, +2.78] | +5.73 [−7.59, +20.69] | −7.27 [−43.77, +36.65] |
| G · Locked | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | +0.88 [+0.40, +1.36] | +2.83 [+0.54, +4.88] | +12.32 [−0.72, +22.53] |
| G · Economy | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | +2.46 [+0.25, +4.25] | −79.69 [−88.66, −62.62] | −29.46 [−46.83, −8.15] |

### Pairs with complete counters

The primary figures above keep every terminal error. This sensitivity check uses only pairs where both arms have complete token and standard credit counters. These rows cannot recover the missing costs.

| Study | Known / terminal | Tokens | Δ tokens % [95%] | Credits | Δ credits % [95%] |
| --- | ---: | ---: | ---: | ---: | ---: |
| C · Fresh | 93/94 | 2,012,522 / 2,024,317 | +0.59 [+0.29, +0.93] | 379.68 / 386.51 | +1.80 [−3.58, +7.35] |
| C · All assigned | 98/99 | 2,098,638 / 2,110,904 | +0.58 [+0.30, +0.92] | 398.15 / 405.20 | +1.77 [−3.44, +6.91] |

### Corrections, reviews and cost per acceptance

The per-acceptance columns divide all final usage, including failures, by the number of accepted results in that arm. First-pass tokens include any first-pass reviews. Counts refer to complete pairs for the corresponding view.

| Study | First tokens | Tokens / accepted | Credits / accepted | Corrections | Reviews |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · Development | 628,798 / 608,131 | 23,289 / 22,523 | 5.34 / 5.07 | 0 / 0 | 7 / 6 |
| B · Validation | 2,537,821 / 2,554,206 | 22,007 / 22,573 | 4.91 / 5.12 | 2 / 1 | 19 / 19 |
| C · Fresh | n/a | n/a | n/a | 1 / 1 | 16 / 16 |
| C · All assigned | n/a | n/a | n/a | 1 / 1 | 16 / 16 |
| B · EvalPlus extension | 8,533,820 / 8,574,170 | 19,484 / 19,443 | 1.52 / 1.62 | 0 / 0 | 3 / 3 |
| D · Aider validation | 1,925,685 / 1,944,754 | 25,661 / 26,549 | 6.79 / 7.17 | 13 / 16 | 8 / 8 |
| D · Aider replay | 576,482 / 581,265 | 20,557 / 20,743 | 5.12 / 5.10 | 2 / 2 | 0 / 0 |
| E · LiveCodeBench | 2,605,303 / 2,614,270 | 19,157 / 19,223 | 1.60 / 1.64 | 0 / 0 | 6 / 6 |
| F · Engineering | 401,055 / 405,073 | 25,066 / 25,317 | 5.39 / 5.59 | 0 / 0 | 6 / 6 |
| F · Aider | 446,553 / 430,228 | 26,896 / 28,916 | 6.20 / 6.94 | 2 / 3 | 4 / 3 |
| G · Locked | 229,501 / 231,521 | 19,125 / 19,293 | 4.12 / 4.23 | 0 / 0 | 1 / 1 |
| G · Economy | 231,170 / 236,857 | 19,264 / 19,738 | 4.25 / 0.86 | 0 / 0 | 1 / 1 |

### Time per task

Median and p95 use final elapsed seconds per arm and task. Elapsed time runs from the first call in each attempt through grading, any review and outcome recording, plus measured policy time. Summing attempts excludes setup and gaps between attempts. Concurrent tasks make these sums different from campaign wall time. Process and policy totals are diagnostics that overlap elapsed time.

| Study | Median s | p95 s | Seconds / accepted | Process s, sum | Policy ms, sum |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · Development | 14.3 / 15.6 | 43.5 / 38.1 | 25.2 / 25.1 | 664.1 / 659.9 | 0 / 929 |
| B · Validation | 14.9 / 15.5 | 76.0 / 75.5 | 25.8 / 27.7 | 2,776.0 / 2,916.8 | 0 / 6,313 |
| C · Fresh | 15.9 / 16.4 | 80.2 / 86.0 | 32.7 / 33.7 | 2,404.6 / 2,502.0 | 0 / 8,545 |
| C · All assigned | 15.6 / 16.0 | 80.2 / 86.0 | 31.6 / 32.5 | 2,459.3 / 2,557.4 | 0 / 8,927 |
| B · EvalPlus extension | 11.9 / 12.3 | 19.4 / 19.8 | 14.4 / 14.7 | 4,863.1 / 5,049.7 | 0 / 27,025 |
| D · Aider validation | 37.6 / 39.9 | 164.2 / 163.9 | 55.8 / 59.0 | 4,348.1 / 4,607.6 | 0 / 8,853 |
| D · Aider replay | 31.4 / 34.4 | 60.8 / 86.9 | 35.5 / 39.6 | 975.8 / 1,093.2 | 0 / 1,962 |
| E · LiveCodeBench | 15.8 / 16.9 | 76.1 / 61.5 | 24.7 / 25.0 | 3,028.7 / 3,042.9 | 0 / 9,900 |
| F · Engineering | 28.8 / 31.2 | 63.9 / 86.7 | 29.8 / 33.2 | 469.8 / 523.3 | 0 / 1,245 |
| F · Aider | 33.0 / 36.9 | 81.1 / 104.5 | 50.3 / 49.4 | 616.7 / 743.7 | 0 / 2,113 |
| G · Locked | 15.8 / 15.2 | 42.4 / 51.7 | 18.0 / 20.3 | 212.1 / 238.6 | 0 / 613 |
| G · Economy | 16.7 / 12.5 | 60.4 / 36.7 | 20.8 / 14.7 | 245.2 / 171.4 | 0 / 704 |

## What drove the differences

**Development A.** On one Terminal-Bench task, Lane failed checks and skipped review. Native passed checks but the reviewer blocked acceptance. Both failed acceptance. With that task included the token change was −3.29%. The other 27 pairs alone give +0.24%.

**Validation B.** Lane used 16,385 more tokens on the first pass. Native then spent 36,967 tokens on two corrections and recovered one acceptance. Lane spent 19,117 on one correction. Lane finished 1,465 tokens lower overall while using more tokens on 108 of 121 cases. The median paired difference was +86 tokens. All three final acceptance disagreements favoured native. Two were functional losses and one was a review block on a flagged case.

On the 107 B pairs with zero initial cached tokens across all calls, standard credits changed by +1.00% and elapsed time by +4.99%. Cache hits in this diagnostic can come from reviews or corrections as well as the first build.

**Confirmation C.** Both arms timed out on the Terminal-Bench 2.0 Scheme task at the 240-second solver limit. Each timed-out attempt failed with no final token receipt. The measured elapsed time is retained. No timing or token estimate replaces a missing observation.

### Fresh C by family

| Family | Pairs | Functional | Accepted | Tokens | Credits | Elapsed s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Engineering | 35 | 33 / 33 | 32 / 33 | 818,404 / 820,716 | 167.95 / 174.08 | 642.7 / 641.6 |
| HumanEval+ v0.1.10 | 10 | 10 / 10 | 10 / 10 | 173,127 / 173,725 | 11.47 / 11.55 | 131.2 / 129.1 |
| MBPP+ v0.2.0 | 10 | 10 / 10 | 10 / 10 | 171,129 / 171,801 | 13.26 / 7.73 | 110.6 / 113.0 |
| LiveCodeBench Lite v6 | 10 | 10 / 10 | 10 / 10 | 177,121 / 178,649 | 9.92 / 13.78 | 147.9 / 174.3 |
| Aider Polyglot | 12 | 11 / 11 | 11 / 11 | 255,998 / 259,018 | 59.93 / 62.28 | 508.2 / 546.7 |
| SWE-bench Verified | 4 | 2 / 2 | 2 / 2 | 108,649 / 109,136 | 27.43 / 27.71 | 170.2 / 175.1 |
| SWE-bench Multilingual | 4 | 2 / 2 | 2 / 2 | 94,802 / 96,128 | 30.29 / 31.41 | 307.5 / 328.8 |
| SWE-bench Pro public V2 | 4 | 4 / 4 | 4 / 4 | 79,153 / 79,326 | 20.20 / 20.17 | 130.2 / 129.4 |
| Terminal-Bench 4.1.0 | 1 | 1 / 1 | 1 / 1 | 31,952 / 33,886 | 12.78 / 14.66 | 166.4 / 202.7 |
| Terminal-Bench 2.0 | 4 | 2 / 2 | 2 / 2 | n/a | n/a | 435.9 / 423.0 |

### Scheduled order

The table splits B and the primary C view by the arm scheduled first. Token and credit changes use the complete-counter pairs shown under Known. Elapsed time and acceptance use all terminal pairs. Different case mixes and cache histories prevent a causal interpretation.

| Study | First arm | Final / plan | Accepted | Known | Tokens | Credits | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B · Validation | Native | 61/61 | 59 / 59 | 61 | −0.85% | −0.13% | +2.82% |
| B · Validation | Lane | 60/60 | 58 / 55 | 60 | +0.71% | +3.10% | +6.71% |
| C · Fresh | Native | 48/48 | 41 / 41 | 47 | +0.83% | +4.60% | +5.79% |
| C · Fresh | Lane | 46/46 | 43 / 44 | 46 | +0.35% | −0.95% | +1.88% |

## Coverage and results by family

These descriptive counts use the 1,040 distinct case IDs assigned to the A–F locked High studies. Each appears once. Coverage means assigned IDs over the local engineering set or the named public release. First and final outcomes use the terminal pairs shown. The LiveCodeBench denominator is the test6 shard. Different candidates, splits, graders and prior exposures make these rows unsuitable for a combined release score.

| Family | Coverage | First / final n | First functional | First accepted | Final functional | Final accepted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Engineering A–C | 100/100 | 100/100 | 98 / 98 | 97 / 97 | 98 / 98 | 97 / 97 |
| Engineering F | 16/16 | 16/16 | 16 / 16 | 16 / 16 | 16 / 16 | 16 / 16 |
| HumanEval+ v0.1.10 | 164/164 | 164/164 | 155 / 156 | 155 / 156 | 155 / 156 | 155 / 156 |
| MBPP+ v0.2.0 | 378/378 | 378/378 | 331 / 332 | 331 / 332 | 331 / 332 | 331 / 332 |
| LiveCodeBench Lite v6 | 162/175 | 162/162 | 160 / 160 | 160 / 160 | 160 / 160 | 160 / 160 |
| Aider Polyglot | 171/225 | 171/171 | 151 / 148 | 151 / 148 | 159 / 158 | 159 / 158 |
| SWE-bench Verified | 13/500 | 13/13 | 11 / 11 | 11 / 11 | 11 / 11 | 11 / 11 |
| SWE-bench Multilingual | 13/300 | 13/13 | 9 / 8 | 9 / 8 | 9 / 8 | 9 / 8 |
| SWE-bench Pro public V2 | 11/642 | 11/11 | 11 / 11 | 11 / 11 | 11 / 11 | 11 / 11 |
| Terminal-Bench 4.1.0 | 3/66 | 3/3 | 2 / 1 | 1 / 1 | 2 / 1 | 1 / 1 |
| Terminal-Bench 2.0 | 9/89 | 9/9 | 7 / 7 | 7 / 7 | 7 / 7 | 7 / 7 |

| Family | Final tokens | Standard credits | Elapsed s |
| --- | ---: | ---: | ---: |
| Engineering A–C | 2,274,358 / 2,282,683 | 477.76 / 480.78 | 1,693.9 / 1,721.1 |
| Engineering F | 401,055 / 405,073 | 86.25 / 89.47 | 477.1 / 532.0 |
| HumanEval+ v0.1.10 | 2,882,565 / 2,896,555 | 360.12 / 370.82 | 2,069.0 / 2,134.1 |
| MBPP+ v0.2.0 | 6,480,826 / 6,510,689 | 423.47 / 462.43 | 4,843.7 / 4,986.8 |
| LiveCodeBench Lite v6 | 3,045,365 / 3,056,902 | 277.22 / 286.53 | 3,668.1 / 3,739.7 |
| Aider Polyglot | 3,909,974 / 3,987,667 | 991.34 / 1,030.61 | 7,820.7 / 8,176.7 |
| SWE-bench Verified | 310,734 / 312,604 | 81.42 / 82.61 | 563.2 / 585.5 |
| SWE-bench Multilingual | 281,801 / 283,253 | 82.76 / 83.54 | 792.1 / 815.8 |
| SWE-bench Pro public V2 | 252,745 / 254,275 | 62.21 / 63.13 | 381.9 / 399.8 |
| Terminal-Bench 4.1.0 | 115,100 / 96,665 | 43.18 / 42.27 | 560.3 / 642.1 |
| Terminal-Bench 2.0 | n/a | n/a | 554.1 / 564.7 |

The first 100 purpose-built engineering cases split into 20 development, 40 validation and 40 held out. F added 16 distinct cases. G’s 12 new cases and the repeated B controls are excluded from the family totals.

LiveCodeBench Lite uses 162 of 175 problems in the January–April 2025 test6 shard, or 162 of 1,055 in the six-shard release. The original 24 and E’s 138 are disjoint. Three private-test payloads exceeded the decode limit and ten problems required a different output comparator. Known input/output replay tested the grading path only.

Aider covers 27 original cases, 93 additional validation cases, 31 prior-exposed replay names and 20 reserved F cases. An ID includes its language, so exercise names can recur. The other 54 IDs lacked a compatible local starter, toolchain or grading path. Hidden checks and a single permitted correction differ from interactive Aider use.

SWE-bench tasks use selected files and adapted local checks. Pro covers the public V2 subset only. Terminal-Bench 4.1.0 and 2.0 use separate source revisions and local verification. These are prepared programming tasks. The scores do not represent official benchmark submissions, complete repository runs or interactive terminal sessions.

For Terminal-Bench 2.0, the 8 pairs with complete counters used 195,515 / 196,636 tokens and 48.72 / 46.52 estimated standard credits. Full-row usage remains unknown.

### Independent EvalPlus replay

The offline check covered all 1,084 archived first answers for 542 tasks. The 96 answers from the original 48 cases reproduced their local verdicts under the released combined OriginFmt programs. The 988 extension answers already used those programs. All 1,084 base-only verdicts were run separately. No new model calls were needed.

| Release | Cases | Combined native / Lane | Base only native / Lane |
| --- | ---: | ---: | ---: |
| HumanEval+ v0.1.10 | 164 | 155 / 156 | 164 / 164 |
| MBPP+ v0.2.0 | 378 | 331 / 332 | 372 / 374 |
| Both releases | 542 | 486 / 488 | 536 / 538 |

Six combined verdicts differed. Four favoured Lane and two favoured native, a net difference of 0.37 percentage points. The arms agreed on all four tasks with anomalous combined reference checks. Eight HumanEval tasks had appeared in an earlier study. The original 24 HumanEval starters included an extra placeholder exception.

Both base-only disagreements involved a missing math import in published MBPP assertion programs. Six answers passed the combined program and failed the standalone base program. Subtracting the two columns cannot isolate extra-test failures. The separate base-only replay is outside the paired CSVs.

## B crossovers on repeated tasks

The eight validation tasks (025, 028, 029, 035, 051, 053, 054 and 059) were single-file engineering changes without required review. They covered Python, JavaScript and TypeScript and included three easy, three medium and two hard cases. No crossover needed a correction. Functional and accepted counts match on both passes. These small, deliberately selected comparisons cannot identify an optimal model or effort.

### Matched settings

Every row uses the named setting for both native and Lane. Astra High comes from the same eight B validation pairs. Each other row has its own native comparison. Luna covers the three easy tasks only (051, 054 and 059). The specialist row gives both arms the same limited specialist perspective, so it cannot isolate the benefit of adding a specialist.

| Both arms | n / plan | Accepted | Tokens | Credits | Elapsed s | Δ tokens | Δ credits | Δ time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 Low | 8/8 | 8 / 8 | 137,062 / 137,625 | 28.722 / 28.865 | 68.6 / 69.2 | +0.41% | +0.50% | +0.83% |
| Astra 6.3 Medium | 8/8 | 8 / 8 | 137,229 / 137,720 | 28.877 / 28.956 | 70.7 / 76.8 | +0.36% | +0.27% | +8.68% |
| Astra 6.3 High | 8/8 | 8 / 8 | 138,311 / 138,913 | 30.017 / 30.210 | 102.6 / 103.0 | +0.44% | +0.64% | +0.37% |
| Astra 6.3 Extra high | 8/8 | 8 / 8 | 140,556 / 140,865 | 32.202 / 32.106 | 139.2 / 141.5 | +0.22% | −0.30% | +1.67% |
| Astra 6.3 Max | 8/8 | 8 / 8 | 142,022 / 142,514 | 33.671 / 33.750 | 171.3 / 178.6 | +0.35% | +0.24% | +4.22% |
| Sol 6.2 High | 8/8 | 8 / 8 | 157,380 / 157,848 | 9.123 / 9.139 | 158.8 / 159.2 | +0.30% | +0.17% | +0.25% |
| Terra 6.1 High | 8/8 | 8 / 8 | 142,373 / 143,453 | 3.469 / 2.823 | 84.6 / 94.3 | +0.76% | −18.62% | +11.41% |
| Luna 6 High | 3/3 | 3 / 3 | 51,503 / 52,054 | 0.140 / 0.145 | 31.9 / 38.6 | +1.07% | +3.58% | +21.22% |
| Astra 6.3 High + specialist | 8/8 | 8 / 8 | 141,396 / 141,410 | 30.935 / 30.537 | 110.9 / 98.4 | +0.01% | −1.29% | −11.25% |

Both arms accepted every assigned case at each fixed setting. Lane used more total tokens in every row. The changes in estimated credits also reflect cache hits.

### Adaptive settings against prior Astra High controls

Each contrast reuses the same eight native GPT-6.3 Astra High observations. The 48 Lane builds are separate calls. All deltas use the earlier native totals. Repeated exposure, scheduling and changed settings limit attribution.

| Contrast | Lane builds | Accepted | Tokens | Credits | Elapsed s | Δ tokens | Δ credits | Δ time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Effort only | 8× Astra 6.3 Medium | 8 / 8 | 138,311 / 137,719 | 30.017 / 28.977 | 102.6 / 73.0 | −0.43% | −3.47% | −28.87% |
| Model only | 8× Sol 6.2 High | 8 / 7 | 138,311 / 158,264 | 30.017 / 9.243 | 102.6 / 216.6 | +14.43% | −69.21% | +111.12% |
| Auto | 8× Sol 6.2 Medium | 8 / 8 | 138,311 / 155,453 | 30.017 / 8.539 | 102.6 / 115.4 | +12.39% | −71.55% | +12.44% |
| Quality | 8× Astra 6.3 High | 8 / 8 | 138,311 / 139,176 | 30.017 / 30.446 | 102.6 / 107.0 | +0.63% | +1.43% | +4.28% |
| Economy | 8× Terra 6.1 Medium | 8 / 8 | 138,311 / 142,545 | 30.017 / 3.804 | 102.6 / 75.6 | +3.06% | −87.33% | −26.30% |
| Fast | 8× Sol 6.2 Low | 8 / 7 | 138,311 / 153,864 | 30.017 / 8.143 | 102.6 / 82.7 | +11.24% | −72.87% | −19.44% |

Economy accepted all eight while changing tokens by +3.06% and estimated credits by −87.33%. All eight builds used Terra Medium. Model-only and Fast each lost one acceptance. The model’s price and reasoning effort changed in several rows, so the credit differences cannot be attributed to orchestration alone.

### Rate assumptions

The replay applies these standard credit rates per million tokens to the exact accepted model ID. Cached input is removed from the uncached count before pricing. The estimates omit unknown billing adjustments, actual deductions and quota effects.

| Accepted model | Uncached input | Cached input | Output |
| --- | ---: | ---: | ---: |
| `gpt-6.3-astra` | 200 | 10 | 1000 |
| `gpt-6.2-sol` | 50 | 2.5 | 250 |
| `gpt-6.1-terra` | 25 | 1.25 | 125 |
| `gpt-6-luna` | 2.5 | 0.25 | 12.5 |

## Recorded calls and unfinished work for A through G

The study files contain **2,477 distinct call records** (2,475 completed, 2 timeout). These include 140 reviews and 43 calls during corrections. The 48 supplemental references to prior native calls count once in this inventory. Final counters cover 2,475 records and sum to 44,352,120 tokens, a lower bound. Final usage is missing for 2 of these records. This inventory excludes interactive runs, setup and calls absent from a terminal attempt record.

Those records with final usage contain 42,769,835 input tokens (17,425,497 cached) and 1,582,285 output tokens (853,272 reasoning). Cache hits are part of input and reasoning is part of output. The host reported no tools or reroutes. It recorded accepted settings without independently exposing the backend model or effort.

The table counts direct calls, including calls on unmatched arms. The three B crossover rows count calls by manifest for inventory only. Adaptive B has no new native calls. Missing arms are still needed for a complete pair. A terminal model error counts as a failed outcome, even when usage is unavailable. C appears once here.

| Study | Final / plan | Missing arms | Direct calls | Error attempts | No usage | Review blocks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Development | 28/28 | 0 / 0 | 35 / 34 | 0 / 0 | 0 / 0 | 1 / 0 |
| B · Validation | 121/121 | 0 / 0 | 142 / 141 | 0 / 0 | 0 / 0 | 0 / 1 |
| C · All assigned | 99/99 | 0 / 0 | 116 / 116 | 1 / 1 | 1 / 1 | 1 / 0 |
| B · EvalPlus extension | 494/494 | 0 / 0 | 497 / 497 | 0 / 0 | 0 / 0 | 0 / 0 |
| D · Aider validation | 93/93 | 0 / 0 | 114 / 117 | 0 / 0 | 0 / 0 | 0 / 0 |
| D · Aider replay | 31/31 | 0 / 0 | 33 / 33 | 0 / 0 | 0 / 0 | 0 / 0 |
| E · LiveCodeBench | 138/138 | 0 / 0 | 144 / 144 | 0 / 0 | 0 / 0 | 0 / 0 |
| F · Engineering | 16/16 | 0 / 0 | 22 / 22 | 0 / 0 | 0 / 0 | 0 / 0 |
| F · Aider | 20/20 | 0 / 0 | 26 / 26 | 0 / 0 | 0 / 0 | 0 / 0 |
| G · Locked | 12/12 | 0 / 0 | 13 / 13 | 0 / 0 | 0 / 0 | 0 / 0 |
| G · Economy | 12/12 | 0 / 0 | 13 / 13 | 0 / 0 | 0 / 0 | 0 / 0 |
| B · Effort | 32/32 | 0 / 0 | 32 / 32 | 0 / 0 | 0 / 0 | 0 / 0 |
| B · Family and specialist | 27/27 | 0 / 0 | 27 / 27 | 0 / 0 | 0 / 0 | 0 / 0 |
| B · Adaptive | 48/48 | 0 / 0 | 0 / 48 | 0 / 0 | 0 / 0 | 0 / 0 |

Every planned comparison has a terminal outcome on each arm. An error remains a terminal outcome.

The export records the following attempt errors by manifest and arm. It includes 1 `hold-heldout-c` lane build timeout, 1 `hold-heldout-c` native build timeout.

### Resource checks and interrupted review

Ten resource checks stopped before a thread or model turn began. These included two D validation builds, three E builds, four F Aider builds and one native F Aider review. The stopped checks used 6.263 seconds of process time in total. This time is a separate diagnostic and is not added to gross elapsed time.

The separate recovery record preserves all ten stops. Of those ten requests, 10 have a later model record in this export. The amendment allowed the unissued work to proceed under the same assignment. Completed and failed model turns were retained.

The native reviewer resumed on the original Go crypto-square patch. The main F Aider elapsed total includes the pause. That pair took 236.0 / 35.8 seconds (native / Lane). Across the other 19 pairs alone, elapsed time was 670.2 / 804.5 seconds, a change of +20.04% compared with −7.27% including the interrupted pair. No pause duration was imputed.

## Frozen inputs and limits

The identifiers below are SHA-256 prefixes. The two EvalPlus CSVs partition one manifest. The family, effort and adaptive B files each contain multiple settings. The full digests and trial IDs in the study files identify the exact comparisons. Earlier D and E confirmation plans with no calls were superseded before the two F confirmation runs. E’s LiveCodeBench work stayed on E.

| Study file stem | ZIP | Split | Planned pairs | ZIP digest | Manifest digest |
| --- | --- | --- | ---: | ---: | ---: |
| `bench-dev-a` | A | dev | 28 | `07687c999a30` | `d98190e96bc8` |
| `sweep-validation-b` | B | validation | 121 | `1a105191710c` | `19ab99538e06` |
| `sweep-effort-b` | B | validation | 32 | `1a105191710c` | `21abfe40d425` |
| `sweep-family-b` | B | validation | 27 | `1a105191710c` | `6c8918f0d7b9` |
| `sweep-adaptive-b` | B | validation | 48 | `1a105191710c` | `51b7ebf21e2f` |
| `extended-full-evalplus` | B | validation | 494 | `1a105191710c` | `670376a91b67` |
| `hold-heldout-c` | C | heldout | 99 | `9f81f6036c5b` | `3efa3ce915ca` |
| `final-poly-validation` | D | validation | 93 | `94652e2bb8a0` | `6ecf193701b1` |
| `final-poly-replay` | D | replay | 31 | `94652e2bb8a0` | `913a98eacc4a` |
| `confirm-lcb-validation` | E | validation | 138 | `65421ffefbce` | `12d7d14ef9de` |
| `rc-engineering-heldout` | F | heldout | 16 | `8e77de7331bf` | `9e79fec24dc6` |
| `rc-poly-heldout` | F | heldout | 20 | `8e77de7331bf` | `9248cfe4a506` |
| `sealed-cross-heldout` | G | heldout | 24 | `9be057825b93` | `401003ec2620` |

The cases were selected for local feasibility and grading compatibility. Public tasks may have prior exposure. Isolated graders used hidden checks, with command exits or numbered results depending on the family. The exports cannot prove that every intended test ran or rule out grader interference. Separate review threads do not establish the absence of critical regressions. No correction in this export reached a separate review call. These figures describe the recorded workflow for each snapshot only.
