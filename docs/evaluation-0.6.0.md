# Evaluating LaneOrchestrator 0.6.0

We compare the same task on clean copies of the same source. A task counts as verified only after the external checks and any required independent review pass. Both arms keep the same scope, tools and verification rules. A failed implementation stays in the denominator. An independent reviewer can still block a patch that passes the tests.

## Development sample

The first 28 pairs used GPT-6.3 Astra High on a fixed snapshot. Both sides completed 27 of 28 tasks after review. Both passed all 20 of the original engineering scenarios. The stream-processing case illustrates why we count two kinds of evidence. The LaneOrchestrator patch failed an idle-source check. The native patch passed the external checks and an independent reviewer identified a merge defect.

| Measure | Native | LaneOrchestrator |
| --- | ---: | ---: |
| Passed external checks | 28/28 | 27/28 |
| Accepted after required reviews | 27/28 | 27/28 |
| Model calls including reviews | 35 | 34 |
| Reported tokens | 628,798 | 608,131 |

LaneOrchestrator used 3.3% fewer reported tokens on this development sample. One fewer review ran because its prerequisite failed. This difference alone cannot establish a routing advantage. This study compares bounded implementation requests with complete source supplied to the model. It excludes interactive repository exploration, which we measure separately.

## Historical comparison

See the [earlier matched comparisons](benchmarks.md) for separate experiments. Their prompts, measured boundaries and tasks differ. A percentage from one study cannot predict the cost of the next repository task.
