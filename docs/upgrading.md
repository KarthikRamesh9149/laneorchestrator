# Release channels, upgrades and removal

## Choose a source

| Source | What it contains | Update behavior |
| --- | --- | --- |
| [v0.5.0](releases/v0.5.0.md) | [Routing v3](routing-v3.md), focused source reads and scoped specialist briefs | Refresh the plugin. Matching v0.4.0 profiles can stay in place. |
| [v0.4.0](releases/v0.4.0.md) | First version with routing v3 by default | Upgrade the plugin to get the more focused workflow |
| Historical `v0.3.0` tag | Pinned Astra-led schema-2 workflow | Check its assets, attestation and release evidence |
| `v0.2.4` | The previously published fixed-lane version | Immutable release; does not contain Astra support |

Use the Git commit as well as the version when reporting a source issue. Merging
source changes does not publish a release or create a tag. Check the repository's
release page for available tagged releases and their evidence.

For a pinned installation, check the [release list](https://github.com/KarthikRamesh9149/laneorchestrator/releases)
for v0.5.0, its checksums and attestations. Once verified, register that tag in a fresh Codex home.

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.5.0
codex plugin add laneorchestrator@laneorchestrator
```

To install the historical `v0.3.0` snapshot, verify the release evidence first, then run the following commands.

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.3.0
codex plugin add laneorchestrator@laneorchestrator
```

The [source quickstart](getting-started.md) covers setup and diagnostics. Verify that the installed skill and CLI come from the intended version. Ordinary skill requests need no flag or preset change. Existing CLI callers still receive schema 2 from `orchestrate`. To adopt schema 3 in an integration, pass `--v3` and follow the [host integration guide](routing-v3.md#host-integration). Before returning to a schema-2 workflow, replace any v3-only `selected` preset through a reviewed [configuration change](configuration.md).

## Moving from v0.4.0

Update the plugin registration using the steps below. Check `version --json`, `doctor --json` and `status --json` from the new checkout. The package and both manifests should report 0.5.0. A managed profile can still show template version 0.4.0. If the contents and receipts match, skip profile migration and open a new Codex task. Investigate unexpected differences before applying any update.

## Switch an existing installation to a reviewed checkout

1. Finish active work using the old profiles. Record the source/tag you currently use and keep any local edits.
2. Obtain the intended source checkout using the [quickstart](getting-started.md). Review its commit, changelog and CI.
3. From a directory outside the installed plugin cache, remove the old plugin registration and then its marketplace registration. Removing the plugin also removes its cached working directory.

```sh
codex plugin remove laneorchestrator@laneorchestrator
codex plugin marketplace remove laneorchestrator
```

4. From the new `laneorchestrator` checkout, register and install it:

```sh
codex plugin marketplace add .
codex plugin add laneorchestrator@laneorchestrator
```

5. If you have no managed profiles, run the interactive `setup` command. If you already have old profiles, migrate **both** sets through the reviewed lifecycle below. Exact v0.1.0 defaults and the repository's initial pre-v0.1.0 control profiles can use `profiles adopt preview`; unknown or user-edited files remain refused. Do not repair modes or overwrite files by hand.

Every module command below runs from the checkout. Prefix the command fragments with `python3 -m laneorchestrator`.

| Step | Command fragment | What to inspect |
| --- | --- | --- |
| Preview exact legacy adoption, when reported | `profiles adopt preview --json` | Four recognized legacy files, proposed contents, private modes and receipt |
| Apply exact legacy adoption | `profiles adopt apply --token <bound-token> --approval approve:<approval-digest> --json` | Use only the token and digest from the reviewed adoption preview |
| Preview core migration | `profiles update preview --json` | Four destinations, proposed contents, exact changes |
| Apply that preview | `profiles update apply --token <bound-token> --approval approve:<approval-digest> --json` | Use only the token and digest from the preview you just approved |
| Preview specialist migration | `voltagent update preview --json` | All recognized old/current/missing specialist states |
| Apply that preview | `voltagent update apply --token <bound-token> --approval approve:<approval-digest> --json` | Refuses unknown or user-edited files |
| Check files | `doctor --json`, `status --json`, `voltagent status --json` | No unresolved relevant drift or missing profiles |

The placeholders are not usable approvals. Never copy tokens from another operation. Core updates keep managed backups. The specialist updater restores exact previous bytes after handled failures; it is not a general history store or a crash-atomic transaction across 172 files. Keep a separate backup of any custom content you maintain.

6. Open a new Codex task. If the host still advertises fixed `model` or `model_reasoning_effort` settings on the managed profiles, reload the client and recheck. Disk updates alone do not establish that the running host reloaded them.
7. Try a bounded task. Confirm that the chosen settings are passed at launch and that the final handoff reports real verification. Runtime-observed settings may remain unknown if the host does not expose them.

## Future updates

A marketplace refresh does **not** silently move a pinned installation to another release tag. To switch tags or a local source, remove and register the intended source explicitly. For a local checkout, fetch and review upstream changes before refreshing the plugin. Avoid updating files underneath a running agent.

Read the changelog for profile migration requirements; a new plugin version does not necessarily require rewriting profiles. Changing only model/thinking preferences in the current dynamic profiles does not require regeneration.

## Remove LaneOrchestrator

While the plugin or source checkout is still available, inspect `voltagent uninstall preview` and `profiles uninstall preview`. If desired, apply each separately with its matching reviewed token and approval. Only recognized managed files are removed; unrelated files remain untouched.

Then remove the plugin and marketplace using the two removal commands above. This does not remove LaneOrchestrator-managed profiles or configuration by itself. Configuration can remain for a future installation. Do not broadly delete your Codex directory.

## Recover from a failed migration

Stop using expired previews. Inspect the error and current `status` output. For a known partial specialist state, create a fresh `voltagent update preview`; for a recognized unreceipted historical control set, use `profiles adopt preview`; for a user-edited profile, compare and preserve your edits before deliberately reconciling it. See [troubleshooting](troubleshooting.md). Never remove a conflict merely because its filename starts with LaneOrchestrator.
