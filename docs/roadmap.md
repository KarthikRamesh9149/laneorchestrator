# Roadmap

This is an engineering direction, not a delivery-date or model-performance promise.

## v0.4.0 source

Plain `$laneorchestrator` uses [routing v3](routing-v3.md) by default. The skill plans assignments, keeps the active model and thinking level unless changes are authorised, and reserves launches in a [task ledger](ledger.md). The [host adapter](host-adapter.md) is optional. Existing CLI integrations still receive schema 2 from unversioned `orchestrate`.

## Historical v0.3.0 release line

- Astra-led, task-specific model and thinking selection.
- Model-neutral core and specialist profiles with reviewed migration.
- Configuration previews, profile lifecycle controls and isolated execution evidence.
- A source quickstart, adaptive workflow examples and recovery documentation.

These Astra changes belong to the `v0.3.0` release line. Check the release assets
and verification evidence when choosing a pinned installation. See [release channels](upgrading.md).

## Next priorities

1. Keep release gates and public pinned-installation checks reproducible for each release.
2. Improve clean-install and migration usability from actual user reports.
3. Expand execution evidence to cover host-loaded named profiles and routing quality, keeping accepted settings separate from runtime observations.
4. Improve discovery relevance using versioned, reviewed evaluation cases.

Native Windows mutation remains deferred until equivalent filesystem protections are implemented and verified. Broader model support depends on what the active Codex host exposes.

Use [Discussions](https://github.com/KarthikRamesh9149/laneorchestrator/discussions) to describe a workflow problem and [contributing](../CONTRIBUTING.md) for scoped fixes.
