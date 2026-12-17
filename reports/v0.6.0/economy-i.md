# Candidate I delegated Economy comparison

**Native passed 8/8 functional and 8/8 strict checks. Lane Economy passed 8/8 functional and 8/8 strict checks.** Across 8 complete pairs, Lane’s combined process time was 7.48% lower, its token count was 0.25% higher and its Standard-rate credit equivalent was 39.38% lower.

The H development study informed a general change asking workers to include requested fields and evidence in their final reply. Candidate I used eight fresh tasks and the unchanged H rubric. The literal marker appeared only in the study instructions and tests, outside the plugin. Other product changes and different task sets prevent attributing a difference to the wording alone.

## Matched outcomes

| Task | First | Native | Lane | Lane worker | Native / Lane seconds | Native / Lane estimate |
| --- | --- | --- | --- | --- | ---: | ---: |
| IT01 Source excerpts | Native | Pass | Pass | Terra medium | 67.5 / 53.2 | 11.300 / 6.236 |
| IT02 Leading tab expansion | Lane | Pass | Pass | Luna high | 49.5 / 61.9 | 4.444 / 5.546 |
| IT03 Bounded sample hold | Lane | Pass | Pass | Terra medium | 57.4 / 48.3 | 10.740 / 5.980 |
| IT04 Lift request sweep | Native | Pass | Pass | Terra medium | 58.1 / 48.7 | 10.917 / 5.936 |
| IT05 League fixture rounds | Lane | Pass | Pass | Terra medium | 61.8 / 71.7 | 11.107 / 7.667 |
| IT06 Accession number grouping | Native | Pass | Pass | Luna high | 51.5 / 51.1 | 10.462 / 5.589 |
| IT07 Position-based quiz scoring | Native | Pass | Pass | Terra medium | 67.2 / 57.5 | 11.381 / 6.375 |
| IT08 Timber cut yields | Lane | Pass | Pass | Terra medium | 70.8 / 55.1 | 11.560 / 6.328 |

Pass means both the independent external grade and strict workflow passed. Grade only means the implementation passed with a missed workflow check. Seconds include setup, the coordinator waiting for its worker, verification and any settlement. Concurrent teams can overlap.

## Usage and timing

| Complete pairs | Native | Lane Economy | Change |
| --- | ---: | ---: | --- |
| Coordinator tokens | 744,864 | 747,351 | 0.33% higher |
| Worker tokens | 601,489 | 602,355 | 0.14% higher |
| Combined tokens | 1,346,353 | 1,349,706 | 0.25% higher |
| Cached input | 1,052,592 | 1,105,757 | 5.05% higher |
| Combined process seconds | 483.8563 | 447.6820 | 7.48% lower |
| Standard credit equivalent | 81.9117 | 49.6559 | 39.38% lower |
| Same calls priced without cache | 281.9042 | 168.4480 | 40.25% lower |

Lane had a lower estimate on 7/8 pairs and shorter process time on 6/8. Input cache shares were 79.1% for native and 82.9% for Lane. [Recorded Standard rates](https://learn.chatgpt.com/docs/pricing#token-rates) apply to each actor’s uncached input, cached input and output. Actual charges were unavailable.

Across all 16,777,216 paired task resamples, the descriptive 95% interval was -17.29% to +4.81% for process time and -45.28% to -29.04% for the Standard estimate. One run per task and arm limits generalisation.

| Subset | Pairs | Process time | Tokens | Standard estimate |
| --- | ---: | --- | --- | --- |
| Routine code | 6 | 12.59% lower | 0.81% higher | 42.51% lower |
| Mechanical changes | 2 | 11.91% higher | 1.36% lower | 25.31% lower |
| Two files | 3 | 19.28% lower | 0.27% higher | 44.69% lower |
| Native first | 4 | 13.77% lower | 4.58% lower | 45.22% lower |
| Lane first | 4 | 1.06% lower | 4.96% higher | 32.58% lower |

## Evidence

Each team used one GPT-6.3 Astra High coordinator and one fresh worker. Native workers kept Astra High. The actual I package selected GPT-6.1 Terra Medium for routine work and GPT-6 Luna High for mechanical work with explicit permission. Both coordinators received the same Python specialist perspective. Host events confirm settings and lineage. They cannot independently attest the model service or custom profile loading.

All 22 starter, reference and regression controls behaved as expected. Twelve synthetic scoring controls included four correct implementations with missing final markers. All four lost strict credit. The live audit covered 16 teams and 32 actor records. Fresh nonroot Docker containers reproduced each grade without network or host mounts. Native had 0 nonzero shell commands and Lane had 4. No model run was retried.

Strict success requires confirmed worker settings, reconciled usage, a captured final marker, worker ownership, a successful coordinator diff and assertions after handoff, and an accepted single-launch ledger outcome for Lane. See the [team records](interactive/release-i-economy.csv) and [separate H and I groups](interactive/release-i-economy-groups.csv). The groups overlap and must be read separately.

On IT05, two coordinator checks used incorrect examples for a single entrant and duplicate names. The corrected assertions and external grade passed without changing the worker’s files. The recorded usage includes both failed checks.

Commit `ba938bb7575cc876770bd0f8e0c42bd2b7605db1`. Archive SHA-256 `d42e43a4f9087e73c6169546d699302211923629c018e9f8ce78fd59dfb64590`. Preregistered manifest SHA-256 `746d54a2a934ae8392d480509e565aa924cfbc18b107085d57c0e30032928675`.
