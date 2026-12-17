# Compatibility

## Runtime contract

LaneOrchestrator v0.6.4 is a **skills-only desktop plugin**. It requires a Codex client with plugin support and a local executor. The supported interpreter range is Python 3.9-3.14 with zero runtime dependencies beyond the standard library. Use Git and the Codex CLI for the [repository marketplace install](getting-started.md).

The plugin contains `$laneorchestrator` and `$laneorchestrator-setup`, local helpers and bundled profile templates. It has no hosted app, remote executor, bundled MCP service or account system. Check the [repository release](releases/v0.6.4.md) for the desktop ZIP and separate source downloads. A Git marketplace registration does not imply a public directory listing.

| Interface | Behaviour |
| --- | --- |
| `$laneorchestrator-setup` | Checks the installed plugin and offers [optional activation](onboarding.md). Invoke it directly if **Set up** is unavailable. |
| `$laneorchestrator` | Uses [routing v3](routing-v3.md) by default. Handles bounded work directly when permitted. |
| `orchestrate --v3` | Schema-3 assignment card, or an owner summary with `--brief`. Supports [per-task priorities](operating-modes.md). |
| `orchestrate` | Schema-2 scope card for existing integrations, as in the historical `v0.3.0` workflow. |
| `orchestrate --legacy` | Schema-1 fixed-lane card. A missing router profile returns `ROUTER_MISSING`. |
| `doctor --essential` | Skips the Codex CLI probe and global profile checks. Plain `doctor` retains both. |
| `setup` | Optional interactive installation of four controls and all 172 specialists. The JSON form is read-only. |

The CLI JSON envelope stays at schema 1. New configuration writes use schema 2 and schema-1 configurations remain readable. The older `route.py`, `catalog.py` and installer scripts remain compatibility wrappers.

## Operating systems

| Environment | Supported local operations |
| --- | --- |
| macOS and Linux | Read-only commands, reviewed activation, configuration and profile changes. Interactive `setup` requires terminal input and output. |
| WSL | Use the Linux tools, Python interpreter and intended Codex home inside WSL. Confirm the host sees those files. |
| Native Windows | Essential diagnostics, inventory, local catalogue reports and routing from scope facts. Use WSL for full file-backed sessions, dispatch, ledger operations, configuration and profile changes. Native mutations lack equivalent verified reparse-point protections. |

An explicit `CODEX_HOME` must point to an absolute, resolved, user-owned, non-symlink directory without group or other write access. Profiles affect all projects sharing that home. The default is `~/.codex`.

## Check execution separately

In a project, invoke the installed skills. For direct commands, run `python3 -m laneorchestrator` from a trusted source checkout or resolved installed plugin root. Match the module and skill versions before diagnosing behaviour. The desktop ZIP omits repository-only test suites, benchmark data, production media and build scripts.

Delegation requires a loaded, compatible role and effective host permissions. A session can inherit a supported model without allowing automatic selection of unfamiliar alternatives. An exact model and thinking pair must be available together. Review, file isolation and budget requirements still apply. A file on disk or a catalogue entry cannot establish runtime execution. See [upgrading](upgrading.md) and [live validation](live-validation.md).

## Test coverage

The [CI workflow](../.github/workflows/ci.yml) targets Ubuntu and macOS with Python 3.9 and 3.14, plus a native Windows read-only subset at both versions. The protected check named `POSIX Python 3.9 on ubuntu-latest` uses Ubuntu 24.04 for Python 3.9 availability. The Python 3.14 job follows the latest Ubuntu image.

The protected check named `POSIX Python 3.9 on macos-latest` uses the
Intel macOS 26 image. Python 3.14 runs on the default Apple silicon image.
Both run the same full POSIX suite.

The historical `v0.2.3` commit completed that matrix successfully on 2026-08-12. Check the actual results for the exact revision you intend to install. The matrix tests local code. Client integration, model access and observed execution need separate evidence.
