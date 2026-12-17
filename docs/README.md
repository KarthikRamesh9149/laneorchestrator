# Documentation

LaneOrchestrator helps a Codex task owner decide what to do directly, what to delegate and how to verify the result. The local CLI validates decisions and manages profiles. Codex runs the agents.

In [v0.5.0](releases/v0.5.0.md), `$laneorchestrator` uses [routing v3](routing-v3.md) by default. The skill calls `orchestrate --v3` internally. Unversioned `orchestrate` still returns schema 2 for existing integrations, as does the historical `v0.3.0` workflow.

## Start and use

| I want to… | Read |
| --- | --- |
| Install from source and finish a first task | [Getting started](getting-started.md) |
| Understand which version to install or migrate existing profiles | [Release channels and upgrades](upgrading.md) |
| See a small change with proportionate verification | [Small change](examples/small-change.md) |
| Verify a feature across the UI and API | [Notification preferences](examples/normal-feature.md) |
| Understand demanding implementation and independent review | [Event-stream recovery](examples/high-risk-change.md) |
| Split work between two specialists | [Project pagination](examples/parallel-specialists.md) |
| Recover from setup or dispatch problems | [Troubleshooting](troubleshooting.md) |
| Compare native Codex with the skill | [GPT-6.3 Astra results and limitations](../reports/2026-12-17-native-comparison.md) |

## Configure and integrate

- [Configuration](configuration.md): presets, preferences and profile lifecycle.
- [Usage controls](usage-controls.md) explain the [v3 task ledger](ledger.md) and the older snapshot checker.
- The optional [host adapter](host-adapter.md) reads catalogues and events through a connection you supply.
- [Commands](commands.md): module entry point, JSON, setup and advanced operations.
- [Concepts](concepts.md): responsibilities, evidence and selection.
- [Compatibility](compatibility.md): platforms, Python, host requirements and schemas.
- [Dispatch contract](../skills/laneorchestrator/references/dispatch.md): validate settings and launch with explicit model and thinking.

## Verify and contribute

- [Live validation](live-validation.md) separates observed fixture results from unknown backend settings.
- [Benchmarks](benchmarks.md) covers the live comparisons and offline routing checks.
- [Workflow comparison](workflow-benchmark.md) describes how to measure paired tasks, account for corrections and budget for review.
- [Quality-per-budget pilot](../reports/2026-09-10-quality-per-budget-pilot.md) records the budget stop, retained failures and context-loading limitation.
- [User feedback](user-feedback.md) gives a short protocol for trying the skill on your own repository.
- [Security model](security-model.md) and [threat model](threat-model.md) define trust boundaries.
- [Contributing](../CONTRIBUTING.md), [support](../SUPPORT.md) and [roadmap](roadmap.md) explain how to help.
- [Media production](media-production.md) documents the recreated launch workflows.
- [Legacy examples](examples/legacy/normal-feature.md) are retained for existing fixed-lane integrations.

Use the documentation at your checkout's commit or release tag. The launch film illustrates a workflow. Only host evidence can establish what ran.
