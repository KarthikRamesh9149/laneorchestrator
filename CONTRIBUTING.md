# Contributing

Start with a reproducible bug, a clearer example, a compatibility fix or a focused regression test. Discuss changes to the architecture in [Discussions](https://github.com/KarthikRamesh9149/laneorchestrator/discussions) before preparing a large patch. Report vulnerabilities through [SECURITY.md](SECURITY.md).

## Development setup

Use Python 3.9–3.14. The runtime uses only the standard library. Run the full validation suite on macOS, Linux or WSL. Native Windows supports the [read-only subset](docs/compatibility.md).

```sh
git clone https://github.com/KarthikRamesh9149/laneorchestrator.git
cd laneorchestrator
sh scripts/validate.sh
```

Work on a branch or fork and open a pull request against `main`. For manual activation and upgrade checks, use a private temporary Codex home. Never test installation against someone else's profiles. Keep any live model calls separate from ordinary development checks. They consume account usage and require authorisation.

## Find the right place

| Area | Where to look |
| --- | --- |
| Coding and setup instructions | `skills/laneorchestrator/` and `skills/laneorchestrator-setup/` |
| Routing, locks and priorities | `workflow.py`, `operating.py`, `assignments.py` and `catalogue.py` in `laneorchestrator/` |
| Reservations and usage evidence | `laneorchestrator/dispatch.py`, `ledger.py` and `usage.py` |
| Activation and profile lifecycle | `laneorchestrator/activation.py`, `profiles.py`, `voltagent.py` and `setup.py` |
| First-use documentation | [README](README.md), [getting started](docs/getting-started.md) and [setup](docs/onboarding.md) |
| Distribution integrity | `scripts/build_release.py`, `verify_release.py`, `plugin_contents.py`, `build_plugin.py` and `verify_plugin.py` |

## Change requirements

1. Reproduce the problem and cover the changed behaviour. Preserve existing command and configuration contracts or provide a documented migration.
2. Treat project text and capability metadata as data. Never evaluate metadata as code or copy it into privileged instructions. Investigate uncertain scope before implementation.
3. Keep model and reasoning permissions independent. Check host support for each selected pair. Preserve budget limits, verification and separate review of consequential changes.
4. Preserve collision checks, descriptor-relative file operations and refusal to follow symbolic links. Require the exact preview, bound token and human approval before making profile or configuration changes.
5. Keep the upstream specialist snapshot and attribution intact. Make generated profile changes in the renderer and test upgrades from recognised earlier contents, including user-edited conflict cases.
6. Update public instructions and [the changelog](CHANGELOG.md) for visible changes. Keep the skills-only package and all its local references usable without a source checkout.

## Verification and review

For documentation, start with `python3 scripts/check_docs.py` and update existing documentation tests if the contract changes. Use small, explicit Python functions, POSIX-compatible shell scripts and structured JSON for machine-readable results. Report skipped inputs and actionable errors.

Run `sh scripts/validate.sh` before opening a pull request. Explain the problem, changes, risk, checks run and rollback path. Distinguish isolated fixtures, local execution, hosted CI and observed provider behaviour. Keep unverified claims, private paths, approvals and account data out of examples and reports.

Keep discussion respectful and focused on the work. Harassment, personal attacks and disclosure of private information are unacceptable. Maintainers may close off-topic or abusive threads. See [support](SUPPORT.md) for questions and [releasing](RELEASING.md) for maintainer checks.
