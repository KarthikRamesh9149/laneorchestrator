# What happens in a real Codex session?

For a single, well-defined edit, native Codex is a good default. The plugin adds a routing decision. Its main value is making ownership, settings, limits and verification explicit when those decisions matter.

## What did a verified completion cost?

The table counts all attempts, including stops and failures, then divides each arm’s resource totals by its own strict workflow passes. A negative change means Lane used less per pass. The comparison keeps each version and task set separate. Standard credits are estimates. The host did not supply attributable charges or weekly usage. Time is the sum of the measured process durations, with child waits included only once.

| Study | Passes, native / Lane | Tokens per pass | Estimated credits per pass | Seconds per pass |
| --- | ---: | ---: | ---: | ---: |
| H delegated | 8 / 7 | +24.11% | -37.96% | +8.84% |
| I delegated | 8 / 8 | +0.25% | -39.38% | -7.48% |
| I direct | 6 / 6 | -6.20% | +24.51% | +9.62% |
| I context | 6 / 6 | -0.39% | -2.00% | -10.60% |
| K maintenance | 6 / 6 | +10.98% | -3.36% | +0.62% |
| L maintenance | 8 / 7 | +1.28% | +25.55% | +15.13% |
| M maintenance | 8 / 6 | +0.77% | +29.62% | +25.30% |
| N confirmation | 8 / 8 | -25.14% | -5.35% | -8.07% |

The release objective was 20% fewer tokens and estimated credits per verified completion, with equal or better time and quality. The stronger targets were 40% fewer tokens, 50% lower estimates and 25% less time. These are engineering targets. They do not replace earlier registered thresholds or grades. Estimated credits and time per pass are additional descriptive calculations.

## What held up on fresh tasks?

In the [final confirmation](validation-n.md), both arms passed all eight independent grades and all eight workflow checks on GPT-6.3 Astra High. Each Lane run used the guarded direct route once. Reported tokens fell 25.14% across all eight tasks, but uncached input plus output fell just 50 tokens (0.09%). Estimated standard credits fell 5.35% in aggregate and rose 1.16% for the median pair. Lane was faster on five tasks and took 8.07% less summed process time.

The four pairs where native ran first cost Lane an estimated 21.06% more. The four where Lane ran first cost it 23.18% less. With different tasks in the two groups, the sample cannot isolate a cache or order effect. It gives no reliable estimate of weekly allowance savings. The narrow calculation rule still sends longer or ambiguous record changes for review.

## Account for unfinished work

On [eight fresh tasks with M](validation-m.md) all eight Lane sessions requested a single guarded decision. Seven edits passed the external checks. One session stopped for independent review without delivering a change. One working edit failed the strict workflow check because the combined command returned a nonzero status. Native passed all eight checks. Lane used 24.42% fewer total tokens but 0.77% more per workflow pass.

For offline replay, run `python3 scripts/interactive_outcomes.py` from the repository root. Each study stands alone. The calculation divides every attempt's combined cost by the number of verified workflows. A missing counter or zero denominator gives an unknown result. The output covers H and I delegated teams, I direct and context studies, and K through N maintenance edits. It includes medians, nearest-rank p95, wins, ties and losses. On six or eight tasks p95 is the largest observed value of each metric.

## Lower token counts can still cost more

On [eight maintenance tasks with L](validation-l.md) both arms passed the eight external checks. Lane used 11.38% fewer tokens and 0.74% more process time. More of its input was uncached, so the standard-rate estimate rose 9.86%. The four short cases used 28.33% fewer tokens and finished 9.10% sooner. The four longer ones used 4.88% more tokens and took 9.81% longer.

One Lane session changed the objective after a blocked decision. Including every attempt and dividing by workflow passes gives 47,761 tokens per pass for Lane and 47,159 for native. The [guarded command](../../docs/routing-v3.md#short-decisions-for-the-current-owner) now stops such a command chain before the next read.

## The cost of reading twice

On [six maintenance tasks with K](validation-k.md), all 12 implementations and workflow checks passed. The Python definition view returned source in all six Lane sessions. All six then requested surrounding lines. Shell output was 2.1% shorter in total, yet the extra steps brought the same conversation back into context. Lane used 10.98% more tokens and 0.62% more process time. Its estimated standard credits were 3.36% lower. Five of the six pairs used more tokens.

The installed skill now asks the owner to read a small module once and collect the target and relevant callers together for a larger change. The excerpt command remains available. The two kinds of request share a human-output restriction. JSON and full route cards accept neither.

## What changed with candidate I?

* [Eight paired teams](economy-i.md) passed all eight functional and workflow checks per arm. Lane Economy with authorised model and reasoning changes spent 39.38% fewer estimated standard credits. It used 0.25% more tokens. Total process time fell by 7.48%, with an interval that includes a slowdown. On [candidate H](economy-h.md), one Lane worker had missed a required completion marker even though the implementation passed.
* [Six direct edits](direct-i.md) passed in both arms. Lane used 6.20% fewer tokens, but took 9.62% longer and used 24.51% more estimated credits. The native arm reused more cached input.
* [Six larger modules](context-i.md) passed in both arms. Lane used 0.39% fewer tokens, 2.00% fewer estimated credits and 10.60% less process time in total. Only one pair used fewer tokens. The [outlier analysis](context-i-sensitivity.md) shows how a long native turn reversed all three aggregate comparisons. Three Lane excerpts reached the display limit, and all shell commands together returned slightly more text.

The skill now offers a definition view for Python edits. It keeps repeated references from filling a literal search window. These earlier results describe the versions tested.

## Candidate H, six fresh tasks

[Six paired edits](interactive/direct-h.csv) used GPT-6.3 Astra High, a clean session per arm and a task-only macOS sandbox. The Lane arm explicitly invoked the namespaced skill from the verified H package, with Essential and Auto under fixed settings. Each session got the same task, initial Git tree and editing scope as its counterpart. The native sessions had no access to the skill. Each arm went first three times. Automatic skill selection and the desktop interface were outside this test.

| Result | Native | Lane | Relative change |
| --- | ---: | ---: | ---: |
| Passed functional and workflow checks, first and final | 6/6 | 6/6 | Tie |
| Total input | 230,757 | 238,278 | +3.26% |
| Cached input | 180,897 | 212,798 | +17.63% |
| Output, including reasoning | 7,414 | 8,203 | +10.64% |
| Total reported tokens | 238,171 | 246,481 | +3.49% |
| Uncached input plus output | 57,274 | 33,683 | −41.19% |
| Estimated standard credits | 19.195 | 15.427 | −19.63% |
| Combined process seconds | 209.83 | 229.44 | +9.35% |

Each Lane session routed once, kept the work direct and completed with two successful shell commands. Native used two successful commands per session too. All six starters failed and all six references passed. Reverting either changed file in each of the three two-file tasks produced six further failures. Fresh isolated containers reproduced all 12 grades. Strict credit required the correct activation and routing, reconciled counters, in-scope changes and no host refusals.

Lane was slower on all six tasks. Process time includes setup and the first external grade. Totals sum the sessions, some of which overlapped. With one observation per arm and task, the paired 95% bootstrap intervals for relative change were −5.57% to +8.37% for total tokens, −30.54% to −5.31% for the credit estimate and +4.61% to +17.33% for process time. These intervals resample six tasks. They cannot capture repeat-run noise. Cache reuse differed sharply. With the same per-token price for every input, the apparent credit advantage disappears.

The CLI was 0.178.0-alpha.5. The host accepted the requested settings. There is no independent backend attestation. For Astra High the [standard rate card](https://learn.chatgpt.com/docs/pricing#token-rates) gives 200, 10 and 1,000 credits per million uncached input, cached input and output tokens respectively. No thread-level charge was available. The pilot cannot measure personal weekly allowance savings.

Package H came from `db3ee059c4a1e26d66f07b2d4f34faa55b0df5cd`. SHA-256 of the ZIP was `c469107fbfe5a2320b0a22d1ad81a30cc7225c4374b98048d95c69d137e941c3`. The frozen six-task manifest had SHA-256 `338666522cdf25c77381b8982828b3620295610c6e560437235ded65761dad85`.

## Why the earlier failures matter

On [G](interactive/direct-g.csv), the native arm passed all six tasks and Lane passed four functional and three strict checks. The first two Lane attempts hit a sandbox configuration error and were interrupted. Their counters are partial. The four subsequent pairs used an explicitly absent configuration home. One had a rejected request before a successful reformulation. H uses search-only traversal on supported hosts when inspecting parent directories. Unreadable existing settings still block editing. The six H pairs used the original restriction on new tasks. None of the G outcomes were replaced.

Two earlier fixed-setting samples illustrate why route overhead depends on context.

| Separate study | Functional, native / Lane | Total tokens, native / Lane | What happened |
| --- | ---: | ---: | --- |
| [Initial direct](interactive/direct-high.csv) | 6/6 and 6/6 | 248,087 / 284,999 | Extra instructions and repeated context cost 14.88% more tokens |
| [Later direct](interactive/confirm-high.csv) | 8/8 and 8/8 | 356,733 / 322,689 | 9.54% fewer tokens, 11.99% higher estimated credits and 0.73% longer |

Different tasks and versions limit causal comparisons. The [early actor records](interactive/complete-sanitized.csv) include these sessions, exploratory runs, teams and the profile probe. The linked comparison files are views of that evidence. Do not add them to the actor totals.

## What does delegation buy?

* [Paired teams](interactive/paired-team.csv) passed all six functional grades on each side. Strict credit was four native and one Lane. The frozen attribution check could miss a shell edit reported after a change or a different valid command form. Later inspection cannot retroactively give workflow credit. The read-only review used a correct patch, so it says little about defect detection.
* [Parallel investigators](interactive/parallel-arms.csv) followed by one writer passed both integration grades per arm. Neither arm met the strict counterexample requirement. Child activity overlapped, yet Lane took 4.18% longer and raised estimated credits by 30.16% while using 3.19% fewer tokens. The [actor breakdown](interactive/parallel-actors.csv) includes both coordinator turns and both readers. This tests concurrent reading only.
* [Economy with an actual worker on G](interactive/release-g-economy.csv) kept the coordinator on GPT-6.3 Astra High. Native also used that setting for its worker. On the bit-position task, GPT-6.1 Terra Medium helped Lane pass with 133,104 team tokens versus 144,851, 38.96 versus 43.81 seconds and 5.99 versus 9.95 estimated credits. On the line-ending task the GPT-6 Luna High team's grading adapter failed. A later isolated check passed, but the live workflow earned no credit. Native earned both. One successful pair cannot predict a general saving.

Actor counters are counted once. Child waits are already inside parent duration. The host exposed worker settings and lineage. A role name alone does not demonstrate that a particular profile body loaded.

## Why start with Essential?

Three counterbalanced repetitions per configuration isolated the cost of declaring role names and descriptions. Median input was 9,363 tokens with zero specialist declarations, 9,911 with three recommendations for a Python project and 16,326 with all 172. All nine recognition checks passed. This probe disabled tools and launched no children. It measures host context for declarations. Loading full instructions and using a specialist are separate costs.
