# Evaluating LaneOrchestrator 0.6.0

## When to use it

For an isolated fix with a clear check, try native Codex first. If work needs several owners, independent review or a limit on launches, use the plugin to make those decisions explicit. Start with Essential. Activate specialists for work you expect to delegate.

## What changed the result?

| Experiment | Native Codex | LaneOrchestrator | Takeaway |
| --- | --- | --- | --- |
| [Eight fresh maintenance tasks on N](../reports/v0.6.0/validation-n.md) | 8 functional and workflow passes | 8 functional and workflow passes | Reported tokens fell 25.14%, estimated standard credits fell 5.35% and summed process time fell 8.07%. Cached input accounted for 91,331 of the 91,381 tokens saved. |
| [Eight maintenance tasks on M](../reports/v0.6.0/validation-m.md) | 8 passed | 6 workflow passes, 7 functional passes | One blocked task received no edit. Total tokens fell 24.42% but tokens per workflow pass rose 0.77%. |
| [Eight maintenance tasks on L](../reports/v0.6.0/validation-l.md) | 8 passed | 7 workflow passes, 8 functional passes | Reported tokens fell 11.38% overall but rose 1.28% per workflow pass. One session changed the objective after a block. |
| [Six maintenance tasks on K](../reports/v0.6.0/validation-k.md) | 6 passed | 6 passed | After a focused excerpt, all six Lane sessions needed surrounding lines. Reported tokens rose 10.98%. |
| [Eight delegated tasks on I](../reports/v0.6.0/economy-i.md) | 8 passed | 8 passed | Economy changed worker settings with permission. It used 0.25% more tokens, 39.38% fewer estimated credits and 7.48% less time. |
| [Six direct edits on I](../reports/v0.6.0/direct-i.md) | 6 passed | 6 passed | Lane used 6.20% fewer tokens, 24.51% more estimated credits and 9.62% more time. |
| [Six larger modules on I](../reports/v0.6.0/context-i.md) | 6 passed | 6 passed | One unusually long native turn drove the small aggregate token advantage. Lane used fewer tokens in one pair. |
| Six new direct edits on H | 6 passed | 6 passed | Lane used 3.49% more tokens and 9.35% more process time. More cached input lowered its estimated credits by 19.63%. |
| 121 prepared validation tasks on Astra High | 117 accepted | 114 accepted | A 0.057% reduction in tokens came with three fewer acceptances and 4.87% longer elapsed time. |
| 12 new prepared tasks with both arms on Astra High | 12 accepted | 12 accepted | Lane used 0.88% more tokens and took 12.32% longer. |
| The same 12 tasks with separately run controls and authorised Economy choices | 12 accepted | 12 accepted | Lane used 2.46% more tokens, 79.69% fewer estimated credits and 29.46% less elapsed time. |

On those 12 Economy tasks, the host accepted GPT-6.1 Terra Medium for 11 first builds and GPT-6.2 Sol High for one. Native used GPT-6.3 Astra High. The result depends on changing the settings. Economy alone grants no permission to do that. The comparison includes routed generation, external checks and required reviews. Repository discovery, skill loading and interactive delegation were outside this experiment.

## What counts as a success?

The first development run illustrates the difference. Both sides earned 27 of 28 acceptances. A Lane patch for stream processing failed an external check. The corresponding native patch passed, then an independent reviewer flagged a possible merge defect and blocked acceptance. Lane launched one fewer review. Counting tokens without those outcomes would reward stopping early.

Across the snapshot programme, 1,220 comparisons cover 1,101 distinct tasks. Candidates, host settings and grading methods vary. The studies do not establish a universal reduction in usage, an account-level saving or an official benchmark score. The H and I interactive studies used fresh tasks. Earlier interactive trials shared some snapshot IDs. See the [study index](../reports/v0.6.0/README.md) for exact revisions, failures, review outcomes, counter gaps and replay commands.

## Related evidence

* [Interactive edits, teams and context measurements](../reports/v0.6.0/interactive.md)
* [Matched settings, confidence intervals and resource costs](../reports/v0.6.0/results.md)
* [Sources and limits of the public exercises](../reports/v0.6.0/sources.md)
* [Earlier comparisons and offline routing tests](benchmarks.md)
