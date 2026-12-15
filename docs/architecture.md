# Architecture

The dependency-free `laneorchestrator` package runs through `python3 -m laneorchestrator` from a source checkout or resolved installed plugin root. Marketplace users in an arbitrary workspace invoke `$laneorchestrator`, which resolves that root.

The diagram shows the opt-in v3 source preview.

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
- `laneorchestrator.orchestration` composes routing, role evidence, and trusted structured specialist metadata into the schema-2 scope card returned by `orchestrate`; Astra supplies the semantic model/effort decision and `adaptive` validates host-supported selections.
- In the [v3 source preview](routing-v3.md), `workflow` plans work and `assignments` resolves exact settings against the active session. `dispatch` revalidates the card and reserves a launch in the [ledger](ledger.md). The host owns execution and can supply events through the optional [adapter](host-adapter.md).
- `laneorchestrator.config`, `plans`, and `profiles` own schema validation, preview tokens, and safe lifecycle operations.
- `laneorchestrator.doctor` and `diagnostics` provide readiness and stable result envelopes.
- `laneorchestrator.benchmark` evaluates committed policy corpora.

The legacy `skills/laneorchestrator/scripts/route.py`, `skills/laneorchestrator/scripts/catalog.py`, and `scripts/install_agents.py` remain compatibility wrappers through `0.3.0`; they do not own separate routing, discovery, or mutation policy. The guided `setup` command composes the existing exact profile and specialist plans without replacing their lifecycle boundaries.

## Data flow and failure behavior

Capability descriptions and ranking results remain data. The read-only router may select a candidate for later inspection under the host's instruction hierarchy, but cannot delegate authority to metadata. Adaptive tasks use explicit host-supported model/effort selections. Missing settings require reassessment; legacy fixed-lane fallbacks remain isolated to compatibility commands.

Profile and configuration changes are previewed against an exact state and only applied with a reviewed, unexpired bound token and matching explicit `approve:<approval_digest>` value. Native Windows read-only commands are supported, while mutation is disabled; see [compatibility](compatibility.md) and [security model](security-model.md).
