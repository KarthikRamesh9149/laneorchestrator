# Benchmarks

## Live comparisons

The [v0.6.3 studies](../reports/v0.6.3/README.md) separate 32 installed-skill attempts, 36 editor attempts and 188 public exercise attempts. The [LiveCodeBench replay](../reports/v0.6.3/livecodebench/README.md) checks 47 additional projects, 12 reviewer calls, estimated credits, all failures and paired intervals by contest. Earlier [coding and planning studies](../reports/v0.6.2/README.md) retain the misses and unissued assignments.

The [v0.6.1 comparisons](releases/v0.6.1.md#what-do-the-comparisons-show) separate the skill from an optional editor integration. They cover 12 development projects and two fresh sets of eight. A [separate confirmation](releases/v0.6.1.md#can-a-client-balance-time-and-usage) tests an optional editor policy on 12 new JavaScript projects. The offline replay checks all 176 attempts, including unsuccessful work.

The [v0.6.0 findings](evaluation-0.6.0.md) cover earlier builds. The [study index](../reports/v0.6.0/README.md) separates interactive Codex sessions from prepared inputs, lists the public benchmarks and provides an offline replay. All public runs used adapted protocols.

The [new routing scenarios](../tests/test_routing_scenarios.py) add 200 representative decisions and 100 edge cases. They complement the earlier 300 offline cases. A passing route does not establish a successful implementation.

The [December 2026 comparison](../reports/2026-12-17-native-comparison.md) measures code changes made by GPT-6.3 Astra on package snapshots and selected HumanEval and Aider Polyglot exercises. It separates single-owner turns, worker turns and correction attempts. The [measurements](../reports/2026-12-17-native-comparison.csv) include all 156 attempts, including pilot runs that increased overhead.

## Offline routing checks

These deterministic benchmarks measure the preserved legacy routing and catalog behavior. They do not measure Astra decision quality or demonstrate live agent execution.

The separate [adaptive evaluation](../benchmarks/README.md#adaptive-scenario-evaluation) adds 200 normal task packets and 100 extreme edge packets to the offline regression suite. It checks scope, review requirements and model/thinking validation. A bounded opt-in live sample evaluates eight semantic decisions in one call; it does not execute those tasks. Keep these evidence types separate when reporting results.

The committed benchmark is a regression evaluation for the current routing and capability-ranking policy. It does not establish that lexical ranking replaces repository-aware routing.

## Corpus and measurement

The routing corpus contains 200 independently authenticated reviewed cases. The capability corpus contains 25 bounded synthetic catalogs, including mandatory non-applicable, source-precedence, keyword-stuffing, vendor-mismatch, and high-risk-evasion cases. The runner reports route agreement, high-risk recall over non-explicit high-risk cases (so explicit `risk=high` rows cannot inflate the gate), capability top-1 and top-3 recall, repeatability, adversarial pass rate, false-positive escalation, and bounded discovery timing.

The synthetic capability gate is complemented by `benchmarks/real-pack-ranking-corpus-v1.json`: 50 reviewed natural-language requests ranked against all 172 rendered bundled profiles. The permanent 200-scenario integration suite adds 50 routing, 50 real-pack specialist, 50 adversarial/fail-closed, and 50 model/context/route-card cases. Its point-in-time methodology and result are recorded in the [evaluation report](../reports/2026-08-13-laneorchestrator-200-scenario-evaluation.md).

A fresh local run observed 0.985 overall agreement, 1.0 high-risk recall over 30 non-explicit reviewed expected-Sol labels, 1.0 top-1 and top-3 capability recall, 1.0 adversarial pass rate, and 0.03 false-positive escalation. The same run measured maximum-catalog discovery at 0.514 seconds and full evaluation at 2.455 seconds. These are observations from one local environment, not a portable performance claim; the release threshold for bounded discovery is under ten seconds on each release CI job.

Benchmark JSON is generated on demand and is not committed. Maximum-catalog timing measures discovery after temporary fixed-seed fixture creation. The fixture saturates file and byte caps; independent directory and entry caps cannot all be saturated simultaneously without violating the file caps.

See [the corpus notes](../benchmarks/README.md) for labels, adversarial coverage, and further limits. The [roadmap](roadmap.md) records future evaluation work.
