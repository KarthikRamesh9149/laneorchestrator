# Compatibility

## Runtime contract

LaneOrchestrator's support target is Python 3.9-3.14 with zero runtime dependencies beyond the Python standard library. The CLI JSON envelope remains schema 1. New configuration writes use schema 2 and schema-1 configurations remain readable.

| Interface | Payload |
| --- | --- |
| `orchestrate --legacy` | Schema 1 fixed-lane card |
| `orchestrate` without a version flag | Schema 2 scope card, as in the pinned `v0.3.0` workflow |
| `orchestrate --v3` in the [source preview](routing-v3.md) | Schema 3 assignment card |

The release CI matrix covers Ubuntu and macOS on Python 3.9 and 3.14, plus an explicit Windows 3.9/3.14 read-only control-plane partition. The `v0.2.3` release commit completed that matrix successfully on 2026-08-12. Later changes still require their own CI evidence; a past green run does not certify an untested revision.

## Operating systems

macOS and Linux support the read-only control plane and POSIX mutation controls. On Windows, use WSL for profile and configuration mutation. Native Windows supports read-only control-plane commands only; profile and configuration mutation are disabled because equivalent reparse-point protections are not verified.

`CODEX_HOME`, when supplied, must be an absolute, resolved, user-owned, non-symlink directory. A Codex client with Plugin Marketplace support is required for the marketplace installation workflow.

## Compatibility behavior

The legacy `route.py`, `catalog.py`, and installer scripts are compatibility wrappers through version `0.3.0`. The canonical module interface is `python3 -m laneorchestrator` from a source checkout or resolved installed plugin root; marketplace users in an arbitrary workspace use `$laneorchestrator`. The guided setup command requires POSIX/WSL TTY input and output; its JSON form is read-only. Plugin removal does not remove managed profiles or configuration; lifecycle cleanup remains explicit and previewed.

See [getting started](getting-started.md), [commands](commands.md), and [security model](security-model.md).

## Source installation

Check the exact checkout and `orchestrate --help` before using the preview. A package version alone does not establish which features are present. The source quickstart uses a local marketplace. Delegation requires a host that supports the requested agent, model ID and thinking level.

Model-neutral profiles must be loaded into a new task before they can accept per-task settings. The Python version, installed plugin files and disk profile status do not establish model entitlement or runtime-observed execution. See [upgrading](upgrading.md) and [live validation](live-validation.md).
