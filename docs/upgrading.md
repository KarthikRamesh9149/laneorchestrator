# Release channels, upgrades and removal

## Choose a source

| Source | What to expect |
| --- | --- |
| [v0.6.4](releases/v0.6.4.md) | Keep one prepared owner, reconcile a lost connection and check review independence |
| [v0.6.3](releases/v0.6.3.md) | Check capacity without launching workers and inspect an existing budget with `usage status --brief` |
| [v0.6.2](releases/v0.6.2.md) | The router keeps work read-only when you ask for a plan only or defer changes |
| [v0.6.1](releases/v0.6.1.md) | Clearer guidance for describing the actual task and an optional client example in the source archive |
| [v0.6.0](releases/v0.6.0.md) | Two desktop skills, optional specialist activation, per-task priorities and usage reports |
| [v0.5.0](releases/v0.5.0.md) | Focused source reads and scoped specialist briefs |
| [v0.4.0](releases/v0.4.0.md) | First version with routing v3 as the skill default |
| [v0.3.0](releases/v0.3.0.md) | Historical Astra-led schema-2 workflow |
| [v0.2.4](releases/v0.2.4.md) | Historical fixed-lane workflow |
| `main` | Development source that can change between installations |

Check the [release list](https://github.com/KarthikRamesh9149/laneorchestrator/releases), [checksums and attestations](../RELEASING.md) before selecting a tag. A version number on `main` alone does not establish tag availability. Record the commit as well as the version.

For a fresh installation of the verified tag, register the repository marketplace in the Codex home you use with your desktop client.

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.6.4
codex plugin add laneorchestrator@laneorchestrator
```

Open a new task and run `$laneorchestrator-setup` to check the install. [Essential](onboarding.md) leaves existing profiles and preferences in place. To use a development checkout, see [the local installation steps](getting-started.md#install-from-a-local-checkout).

## Moving a host integration to v0.6.4

Existing installed skills and profiles need no new settings. Existing ledgers
continue to track recorded launches. To include coordinator turns, start a
new task with [coordinator tracking](ledger.md#include-the-coordinator).
An old receipt lacks the turn fingerprint needed for automatic reconnect.
Reconcile open work with the original host.

Editor clients using the earlier source example must now
[bind the approved request and workspace](host-adapter.md#send-approved-sources-with-one-worker)
at reservation. Without that approval, keep source in the original workspace
and use ordinary scoped discovery.

## Switch an existing installation

1. Finish active work and reconcile open [task ledgers](ledger.md). Record the current source and any custom changes. Back up the files you maintain privately.
2. Verify the target tag or checkout first. A marketplace refresh keeps the existing pin. To change sources, run the following commands from outside the plugin cache. Check that no other plugin needs the old marketplace before removing it.

   ```sh
   codex plugin remove laneorchestrator@laneorchestrator
   codex plugin marketplace remove laneorchestrator
   ```

3. Register and install the [chosen source](#choose-a-source). The plugin manager handles its cached files. Global roles and configuration have their own lifecycle.
4. Start a fresh task. Ask `$laneorchestrator-setup` to report the installed version, current and legacy IDs, and conflicts. For a manual inspection from the new trusted root, append `version --json`, `doctor --essential --json`, `status --essential --json` or `activate status --json` to `python3 -m laneorchestrator`.
5. Review existing profiles as described below. After changes, open a new task and confirm that Codex loaded the expected roles without stale model or effort pins. Disk status alone cannot establish which settings the host used.

## Moving from v0.6.0, v0.6.1 or v0.6.2

Follow the [source-switching steps](#switch-an-existing-installation) above to change the marketplace pin. You can keep your existing profiles and configuration. The optional client example requires no changes to the installed plugin.

## Moving from v0.4.0 or v0.5.0

**No profiles installed?** Start with Essential. It needs no control or specialist installation. Matching v0.4.0 control templates and their receipts can stay in place.

**Already using specialists?** Update the profiles you use explicitly. The new templates limit every specialist to its assignment and the permissions granted by the host. The generated `browser-debugger` and `docs-researcher` profiles also drop earlier MCP server declarations. Updating the plugin does not rewrite global files.

> `$laneorchestrator-setup Show which specialists I have installed. Preview an update of those IDs only. Wait for my approval.`

The updater recognises exact v0.5.0 model-neutral profiles and the older pinned profiles. A customised file remains a conflict. Preserve your copy, compare it with the proposed content and decide how to reconcile it. Avoid deleting files by prefix.

For manual updates, use `activate preview --tier custom --id python-pro --action update --summary --json` with the actual IDs you want. Repeat `--id` as needed. **Update also installs missing members of the chosen scope.** Choose Complete only if you intend to have all 172 specialists. Follow [review and approval](onboarding.md#review-and-approve) for the exact plan.

## Older control profiles and full packs

Use these commands only for the corresponding managed files. Run them at the trusted plugin or source root with the prefix `python3 -m laneorchestrator`. The four controls use a separate receipt. Exact initial and v0.1.0 defaults without receipts may qualify for adoption.

| Purpose | Command fragment |
| --- | --- |
| Inspect historical controls for adoption | `profiles adopt preview --json` |
| Adopt the reviewed files | `profiles adopt apply --token <bound-token> --approval approve:<approval-digest> --json` |
| Inspect recognised control changes | `profiles update preview --json` |
| Apply that control update | `profiles update apply --token <bound-token> --approval approve:<approval-digest> --json` |
| Inspect a full specialist migration | `voltagent update preview --json` |
| Apply that full migration | `voltagent update apply --token <bound-token> --approval approve:<approval-digest> --json` |
| Inspect the result | `doctor --json`, `status --json`, `voltagent status --json` |

Approve only the exact destinations and contents you reviewed. Replace both placeholders with values from that same preview. Never reuse an expired token or copy one from another operation. Control updates keep managed backups. A crash can interrupt specialist changes between files. Inspect the remaining state and request a fresh preview before continuing. See [troubleshooting](troubleshooting.md).

## Roll back or remove

Unversioned `orchestrate` continues to return schema 2. For schema 3, pass `--v3` and follow [host integration](routing-v3.md#host-integration). Refresh short-lived cards after any upgrade. Before switching back to a schema-2 workflow, replace the v3-only `selected` preset through a reviewed [configuration change](configuration.md).

To reproduce the historical `v0.3.0` workflow, verify that tag and use the same source-switching procedure with its pin.

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.3.0
codex plugin add laneorchestrator@laneorchestrator
```

Reinstalling an earlier plugin leaves newer state, profiles and project edits in place. For cleanup, preview removal of the selected specialists and any separate controls while the helper is still available. Then remove the plugin and review retained data. Follow [removal and recovery](removal.md) and [privacy](../PRIVACY.md) before discarding anything.
