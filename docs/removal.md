# Remove, repair or roll back

Run local commands at the trusted plugin root. A source checkout of the matching release also works. Close other installers and let active workers finish first. The home below means `CODEX_HOME` or its default `~/.codex`.

## Remove optional profiles first

1. Ask `$laneorchestrator-setup` to inspect your installed tiers and preview removal. You can keep the plugin and remove only the specialists you no longer need. If using the CLI, use `activate status --json` and `activate preview --tier custom --id python-pro --action uninstall --json`. To inspect removal of all managed specialists, use the complete tier with the same action.
2. Read the destinations, current hashes and review file. Only apply the precise preview you approve. For a conflict, keep your file, compare it with the bundled original and make a private backup before trying again. Missing or modified files are never permission to replace them. See [onboarding](onboarding.md).
3. If you used the older terminal setup, separately run `profiles uninstall preview --json` and follow the [control profile approval procedure](commands.md#mutating-commands). Verify the resulting inventory and check your custom files.
4. In the plugin manager, remove LaneOrchestrator. With the CLI use `codex plugin remove laneorchestrator@laneorchestrator`. Removing a marketplace is optional and affects the other plugins from that source. Start a fresh session to check loaded agents.

## Remove retained data

Finish or reconcile all tracked tasks. A successful explicit finish removes the database unless retention was requested. To clear a retained closed task, finish it again without retention. Review the remaining task files and settings inside `laneorchestrator` in your Codex home. Copy any configuration, receipts, custom files and backups you want to keep to private storage. After checking there are no managed profiles or open tasks left, move just that state directory to Trash using your file manager. Check the resolved location first. Do not remove the entire Codex home, the agents directory, symlinks or other projects. Review any project brief, external exports and personal backups separately.

## Recover a previous installation

If activation stops early, run status in a new process and preview the remaining files. Discard expired approvals. A hard stop during activation can leave hidden `.laneorchestrator-*.tmp` staging files. A repair only installs the missing active profiles. After all writers stop, inspect any leftovers individually and preserve files of uncertain origin. Never delete an entire agents directory to recover one plugin. If a controlled call stopped reporting, reconcile it against the host before starting another writer. If permissions or receipts no longer match, stop and preserve the files for inspection. A support request should contain only redacted diagnostics.

To revert the plugin code, remove the newer plugin and reinstall a verified earlier tag using the [upgrade guide](upgrading.md). This does not reverse repository edits or migrate state backwards. Keep newer state separate, preserve user-authored files, review previous backups and reapply only compatible settings after inspection. A new installation works without optional profiles.
