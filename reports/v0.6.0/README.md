# LaneOrchestrator 0.6.0 evidence

**Use the plugin when an explicit handoff, budget or independent review helps.** On a straightforward edit, plain Codex often finishes sooner. The experiments found no reliable overall token advantage.

| Question | Evidence | Scope |
| --- | --- | --- |
| How much work does the installed skill add? | [Interactive sessions](interactive.md) | Real shell commands, routing, child turns where used and isolated external grades |
| What happens on the same prepared task at different settings? | [Paired results](results.md) | 1,171 matched comparisons across 1,052 task IDs, candidates A through G |
| How much of each benchmark ran? | [Coverage and supplemental results](coverage.md) | 49 more cases on H, 1,101 distinct task IDs across all snapshot studies |
| Can I inspect the task mix? | [Protocol and limitations](sources.md) · [source IDs](sources.csv) | 973 public IDs, 128 engineering tasks |
| Can I try a local task? | [Objectives](engineering.csv) · [starter files](starters.json) | Each objective names the requested behaviour. The JSON provides the initial files and the permitted scope. |

## Evidence boundaries

The interactive studies include [N confirmation](validation-n.md), [M maintenance](validation-m.md), [L maintenance](validation-l.md), [K maintenance](validation-k.md), [H delegation](economy-h.md), [I delegation](economy-i.md), [I direct edits](direct-i.md) and [I on larger files](context-i.md) with an [outlier check](context-i-sensitivity.md). The [overview](interactive.md) includes earlier failures. For I, J, K, L, M and N the per-session counters also include a SHA-256 digest of the scoped diff and the starter Git tree. Public percentage displays use the retained values. The public actor and group tables overlap. Use one table at a time.

The separate A through H snapshot studies contain 1,220 comparisons. After removing 48 shared control references, 2,593 calls remain. They include 2,443 implementation attempts (51 corrections) and 150 reviews. The 2,591 complete counters report **46,558,493 tokens**. Two timeouts on the same terminal exercise leave the total unknown. Input was 44,811,276 including 17,799,897 cached. Output was 1,747,217 including 956,210 reasoning.

Three final disagreements involved tasks requiring review. The Lane reviewer blocked eng-034, the native reviewer blocked eng-078 and Lane failed both attempts at aider-java-bank-account. A review flag alone cannot establish defect severity. All three corrections requiring review failed the preceding checks. The other 48 corrections had no review requirement.

## Reproduce the analysis

From a source checkout with Python 3.9 or later, run these commands in a POSIX shell.

```sh
python3 scripts/replay_release.py
python3 scripts/paired_evidence.py --strict reports/v0.6.0/snapshots/*.csv > /tmp/lane-evidence.json
python3 -m unittest tests.test_published_evidence tests.test_paired_evidence tests.test_replay_release
```

The first command recomputes the family tables. For a short paired replay, add `--draws 0`. To inspect one case, add `--task eng-001`. For every paired row, match the manifest and trial, then read both arms, all attempts and separate review records. Comparisons can share a control. The accounting block counts each original call once. A blank measurement stays unknown. The [EvalPlus replay](evalplus.csv) grades archived first answers again and adds no model calls.

The 17 sanitised CSVs in `snapshots/` include [the validation run](snapshots/sweep-validation-b.csv) and [a later confirmation](snapshots/hold-heldout-c.csv). They support auditing the arithmetic, setting locks, reported outcomes and recorded hashes. The replay cannot authenticate upstream receipts, re-execute private graders or reproduce a stochastic model response. No chat transcripts, hidden answers, local paths, account details or working copies of third-party repositories are included. Do not execute generated programs on a machine with personal data.

## Interpretation

The snapshot arm measures a real routing decision and fresh Codex turns on prepared inputs. It omits the cost of discovering the repository, loading a skill and deciding what context to send. The interactive studies measure these steps on smaller projects. Results from different revisions, settings, tasks and measurement boundaries stay separate. No public leaderboard submissions were made.

The target was equal or better correctness with no critical regression, at least 20% fewer reported tokens, at least 15% lower estimated standard credits and no increase in elapsed time. A 10% time overrun was a diagnostic threshold. The matched validation missed these targets. A model change can reduce the estimated rate even when the task consumes more tokens. Neither estimated rates nor token counts reveal a user's actual charges or weekly usage.
