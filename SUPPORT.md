# Support

| Need | Where to start |
| --- | --- |
| Install or check the desktop plugin | [First task](docs/getting-started.md) and [setup](docs/onboarding.md) |
| Choose a priority or keep a model fixed | [Operating modes and locks](docs/operating-modes.md) |
| Resolve profile conflicts or remove local data | [Troubleshooting](docs/troubleshooting.md) and [removal](docs/removal.md) |
| Ask a workflow question | [Discussions](https://github.com/KarthikRamesh9149/laneorchestrator/discussions) |
| Report a reproducible bug | [Bug report](https://github.com/KarthikRamesh9149/laneorchestrator/issues/new?template=bug.yml) |
| Propose a focused change | [Feature request](https://github.com/KarthikRamesh9149/laneorchestrator/issues/new?template=feature.yml) |
| Report a vulnerability | [Private security reporting](SECURITY.md) |

## What to include

Tell us the plugin version and source, Codex client and version, operating system, Python version, activation tier and a minimal example. Describe what you expected and what happened. For model-selection issues, distinguish the requested settings from any accepted or runtime-observed settings. If the host supplied no evidence, say so.

Ask `$laneorchestrator-setup` to check the installation without changing profiles. For manual diagnostics from the resolved plugin root or a matching trusted checkout, append the relevant fragment to `python3 -m laneorchestrator`.

| Symptom | Inspection |
| --- | --- |
| Essential setup | `version --json`, `doctor --essential --json` |
| Missing or unexpected specialists | `activate status --json` and the roles loaded in a fresh task |
| Older terminal setup or controls | `doctor --json`, `status --json`, `voltagent status --json` |
| A blocked budget or retry | `usage status --task ID --json` with your local task ID |

**Redact before posting.** Share only relevant diagnostic codes and a small, safe reproduction. Remove credentials, private paths, repository content, task IDs, preview files and approval tokens. Avoid uploading an entire conversation, review file or usage database. See [privacy and local data](PRIVACY.md).

For source-development issues, you can also run this check from the repository root.

```sh
python3 scripts/healthcheck.py
```

Ordinary support requests need no full validation run. This is a community-maintained project with no response-time commitment. Keep exploit details out of public issues.
