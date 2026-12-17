# Compatibility

## Runtime contract

LaneOrchestrator's support target is Python 3.9-3.14 with zero runtime dependencies beyond the Python standard library. The CLI JSON envelope remains schema 1. New configuration writes use schema 2 and schema-1 configurations remain readable.

| Interface | Payload |
| --- | --- |
| `$laneorchestrator` in the v0.5.0 source | [Routing v3](routing-v3.md) by default, via `orchestrate --v3` |
| `orchestrate --v3` | Schema 3 assignment card |
| `orchestrate` without a version flag | Schema 2 scope card, as in the historical `v0.3.0` workflow |
| `orchestrate --legacy` | Schema 1 fixed-lane card. A missing router profile returns `ROUTER_MISSING`. |

The release CI matrix covers Ubuntu and macOS on Python 3.9 and 3.14, plus an explicit Windows 3.9/3.14 read-only control-plane partition. The `v0.2.3` release commit completed that matrix successfully on 2026-08-12. Check the results for the exact revision you plan to install.

The protected check named `POSIX Python 3.9 on ubuntu-latest` uses Ubuntu 24.04 because the runner distribution for 26.04 lacks a Python 3.9 build. The Python 3.14 job continues to run on the latest Ubuntu image.

## Operating systems

macOS and Linux support the read-only control plane and POSIX mutation controls. On Windows, use WSL for profile and configuration mutation. Native Windows supports read-only control-plane commands only; profile and configuration mutation are disabled because equivalent reparse-point protections are not verified.

`CODEX_HOME`, when supplied, must be an absolute, resolved, user-owned, non-symlink directory. A Codex client with Plugin Marketplace support is required for the marketplace installation workflow.

## Compatibility behavior

The legacy `route.py`, `catalog.py`, and installer scripts are compatibility wrappers. Run `python3 -m laneorchestrator` from a source checkout or resolved installed plugin root. Marketplace users in an arbitrary workspace use `$laneorchestrator`. The guided setup command requires POSIX/WSL TTY input and output. Its JSON form is read-only. Plugin removal leaves managed profiles and configuration in place until you explicitly review and apply cleanup.

See [getting started](getting-started.md), [commands](commands.md), and [security model](security-model.md).

## Source installation

Check that the installed skill and CLI come from the same reviewed checkout. Earlier source versions may list `--v3` in `orchestrate --help` while still requiring a flag in the skill. The source quickstart uses a local marketplace. Delegation requires a host that supports the requested agent, model ID and thinking level.

Model-neutral profiles must be loaded into a new task before they can accept per-task settings. The Python version, installed plugin files and disk profile status do not establish model entitlement or runtime-observed execution. See [upgrading](upgrading.md) and [live validation](live-validation.md).
