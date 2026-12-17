# Roadmap

## Current workflow

Plain `$laneorchestrator` uses [routing v3](routing-v3.md) by default. The skill plans assignments, keeps the active model and thinking level unless changes are authorised, and reserves launches in a [task ledger](ledger.md). The [host adapter](host-adapter.md) is optional. Existing CLI integrations still receive schema 2 from unversioned `orchestrate`.

In [v0.5.0](releases/v0.5.0.md), the coordinator passes each reserved specialist a focused assignment. The [local comparison](../reports/2026-12-17-native-comparison.md) records where this helped and where it added overhead.

## Next priorities

1. Compare complete sessions on fresh repositories, including parent coordination, verification and independent review.
2. Measure the quality of automatic model and thinking choices alongside fixed settings.
3. Improve installation and migration using [feedback from real projects](user-feedback.md).
4. Test specialist discovery on a broader range of reviewed tasks.

Native Windows mutation remains deferred until equivalent filesystem protections are implemented and verified. Broader model support depends on what the active Codex host exposes.

Use [Discussions](https://github.com/KarthikRamesh9149/laneorchestrator/discussions) to describe a workflow problem and [contributing](../CONTRIBUTING.md) for scoped fixes.
