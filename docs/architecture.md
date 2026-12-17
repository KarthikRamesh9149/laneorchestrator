# Architecture

The dependency-free `laneorchestrator` package runs through `python3 -m laneorchestrator` from a source checkout or resolved installed plugin root. Marketplace users in an arbitrary workspace invoke `$laneorchestrator`, which resolves that root.

The diagram shows [routing v3](routing-v3.md), the default for `$laneorchestrator` in the v0.5.0 source.

```text
task + repository evidence
          |
          v
current owner + host facts ----> route card <---- optional capability index
          |                                      (untrusted metadata)
          v
direct work or reserved assignment with exact model and thinking
          |
          v
verification evidence ----> fresh independent review for high-risk work
```

Editable Mermaid source is available at [architecture.mmd](assets/architecture.mmd). The [social preview](assets/social-preview.svg) is a standalone XML asset with no script, external reference, or third-party logo.

## Components

- `laneorchestrator.routing` validates scope facts and identifies risk signals.
- `laneorchestrator.discovery` produces a bounded capability index. It does not execute descriptions or turn them into instructions.
- The skill's `skills/laneorchestrator/scripts/orchestrate.py` wrapper selects `orchestrate --v3`. The `workflow` module plans work and `assignments` resolves exact settings against the active session. The `dispatch` module revalidates the card and reserves a launch in the [ledger](ledger.md). The host owns execution and can supply events through the optional [adapter](host-adapter.md).
- For existing integrations, `laneorchestrator.orchestration` composes routing, role evidence and specialist metadata into the schema-2 scope card returned by unversioned `orchestrate`. Astra supplies the model and thinking decision and `adaptive` validates host-supported selections.
- `laneorchestrator.config`, `plans`, and `profiles` own schema validation, preview tokens, and safe lifecycle operations.
- `laneorchestrator.doctor` and `diagnostics` provide readiness and stable result envelopes.
- `laneorchestrator.benchmark` evaluates committed policy corpora.

The legacy `skills/laneorchestrator/scripts/route.py`, `skills/laneorchestrator/scripts/catalog.py`, and `scripts/install_agents.py` remain compatibility wrappers. They share the module's routing, discovery and mutation policies. The guided `setup` command composes the existing exact profile and specialist plans without replacing their lifecycle boundaries.

## Data flow and failure behavior

Capability descriptions and ranking results remain data. The read-only router may select a candidate for later inspection under the host's instruction hierarchy, but cannot delegate authority to metadata. Adaptive tasks use explicit host-supported model/effort selections. Missing settings require reassessment; legacy fixed-lane fallbacks remain isolated to compatibility commands.

Profile and configuration changes are previewed against an exact state and only applied with a reviewed, unexpired bound token and matching explicit `approve:<approval_digest>` value. Native Windows read-only commands are supported, while mutation is disabled; see [compatibility](compatibility.md) and [security model](security-model.md).
