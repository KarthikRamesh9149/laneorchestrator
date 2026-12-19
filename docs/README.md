# Documentation

LaneOrchestrator is a skills-only plugin for Codex desktop. In [v0.6.4](releases/v0.6.4.md), `$laneorchestrator-setup` checks your installation and `$laneorchestrator` helps plan and verify a coding task. Start with Essential to leave global agent profiles and preferences untouched.

## Start and use

| I want to… | Read |
| --- | --- |
| Install the plugin and try a read-only task | [Getting started](getting-started.md) |
| Choose Essential, Recommended, Custom or Complete | [Set up optional specialists](onboarding.md) |
| Set a priority or keep my current model and reasoning effort | [Operating modes and locks](operating-modes.md) |
| Update from an earlier release | [Release channels and upgrades](upgrading.md) |
| Remove profiles, local data or the plugin | [Removal and recovery](removal.md) |
| Resolve a setup or dispatch problem | [Troubleshooting](troubleshooting.md) |
| Check remaining capacity without opening the full task history | [Compact usage status](ledger.md#check-capacity-quickly) |
| Check what was tested | [v0.6.4 results](../README.md#measured-results) · [Earlier coding comparisons](../reports/v0.6.3/README.md) · [Planning comparisons](../reports/v0.6.2/README.md) · [Public benchmarks](evaluation-0.6.0.md) |

## Follow an example

- [Correct one heading](examples/small-change.md) with a single owner and a diff check.
- [Save notification preferences](examples/normal-feature.md) and check the result after reloading.
- [Add project pagination](examples/parallel-specialists.md) across separate API and client files.
- [Recover an event stream](examples/high-risk-change.md) with an independent review of the verified change.
- [Watch One last feature](media-production.md) or read the transcript and check the comparison with native Codex.

## Configure and integrate

- [Concepts](concepts.md) and [architecture](architecture.md) explain which decisions belong to Codex and which checks run locally.
- [Configuration](configuration.md) covers saved presets and profile lifecycle. [Compatibility](compatibility.md) covers Python, platforms and client requirements.
- [Commands](commands.md) lists the local Python interfaces. The skill uses [routing v3](routing-v3.md) by default. Unversioned `orchestrate` still returns schema 2. The [fixed-lane examples](examples/legacy/normal-feature.md) cover older integrations.
- The [dispatch contract](../skills/laneorchestrator/references/dispatch.md) covers settings, reservations and launch evidence. The optional [host adapter](host-adapter.md) reads catalogues and events through a connection you supply.
- The [task ledger](ledger.md) tracks budgets and reported usage. [Usage controls](usage-controls.md) also describes the older read-only snapshot checker.

## Verify and contribute

- [Live validation](live-validation.md) distinguishes observed task outcomes from unknown backend settings. [Benchmarks](benchmarks.md) covers offline routing checks and earlier comparisons.
- Read the [earlier GPT-6.3 Astra comparison](../reports/2026-12-17-native-comparison.md), [paired evaluation protocol](workflow-benchmark.md) and [budget-stopped pilot](../reports/2026-09-10-quality-per-budget-pilot.md) for methods and limitations.
- Review [privacy](../PRIVACY.md), [terms](../TERMS.md), the [security model](security-model.md) and the [threat model](threat-model.md).
- [Support](../SUPPORT.md), [feedback](user-feedback.md), [contributing](../CONTRIBUTING.md) and the [roadmap](roadmap.md) explain how to report problems and help with changes.

Use the documentation at the commit or tag you installed. Only evidence from the active host can establish which agents and settings actually ran.
