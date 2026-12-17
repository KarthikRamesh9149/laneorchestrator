# Architecture

The desktop plugin has two skills. `$laneorchestrator` coordinates a coding task. `$laneorchestrator-setup` inspects the installation and guides optional profile changes. Each skill resolves its own installed helper from the plugin directory. For direct integration, run `python3 -m laneorchestrator` from a trusted source checkout or resolved installed plugin root.

## How a task moves through the system

```text
request + project evidence + host permissions
                     |
                     v
           current Codex owner <---- optional specialist suggestions
                     |
                     v
   investigate, work directly or plan assignments
                     |
                     v
     reserve any required review before editing
                     |
                     v
       owner edits or host launches workers
                     |
                     v
     integrate and verify the exact final diff
                     |
                     v
  obtain any required independent review and report
```

The [editable Mermaid diagram](assets/architecture.mmd) shows the [routing v3](routing-v3.md) decisions, including when to stop. The [earlier social preview](assets/social-preview.svg) remains a standalone XML asset.

## Components

| Area | Responsibilities |
| --- | --- |
| Scope and discovery | `routing` validates facts and recognises risk signals. `discovery` ranks bounded metadata without executing descriptions. |
| Priorities and settings | `operating` applies one request's priority and permissions. `catalogue` reduces supplied host capabilities. `assignments` checks the exact role, model and reasoning effort. |
| Planning and dispatch | `workflow` prepares a short decision or private card. `dispatch` revalidates host and task evidence before reserving work. Codex launches the worker. |
| Usage and verification | `ledger` records reservations, review holds, retries and outcomes. `usage` checks counters and estimates. The optional [host adapter](host-adapter.md) consumes events through a caller-supplied connection. |
| Setup and changes | `activation` scopes specialist changes. `voltagent` verifies the pinned source and generates profiles. `config`, `plans` and `profiles` validate settings, approvals and control files. `setup` manages the interactive combined installer. |
| Diagnostics and development | `doctor` checks readiness. `diagnostics` formats results. The source checkout includes the benchmark corpus and distribution tools. |

## Trust boundaries

The planner runs locally. It can use a host-confirmed neutral role and a short specialist description without installing global profiles. Only the host can grant read or write access, confirm isolation and report observed settings. A role name or description carries no permission. See [operating modes](operating-modes.md) and [task accounting](ledger.md).

Profile and configuration changes require an exact preview and approval. The installer refuses changed or unsafe destinations. Profiles, plans, receipts and usage data have different lifetimes from the plugin cache. See [privacy](../PRIVACY.md), [removal](removal.md) and [the security model](security-model.md).

## Compatibility

For existing integrations, `orchestration` composes the schema-2 card returned by unversioned `orchestrate`. Astra supplies the model and thinking decision. `adaptive` validates the selection. The original `route.py`, `catalog.py` and `scripts/install_agents.py` remain compatibility wrappers. See [commands](commands.md) for the supported interfaces.
