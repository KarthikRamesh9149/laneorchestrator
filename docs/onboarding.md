# Set up LaneOrchestrator

Choose **Set up** in a host that supports [plugin onboarding](https://developers.openai.com/plugins/build/plugins#add-an-onboarding-skill) or invoke the [setup skill](../skills/laneorchestrator-setup/SKILL.md) directly in Codex.

> Use $laneorchestrator-setup to check this installation. Show which specialists could help here and wait for my approval before installing any.

**Essential works without installing profiles.** You can start with a read-only task immediately. Adding specialists affects other projects using the same Codex home. Installed files do not grant permissions, change your selected model or reasoning effort, or satisfy an independent review requirement.

## Check what is available

The skill uses a local Python 3.9 to 3.14 interpreter and the [packaged helper](../skills/laneorchestrator-setup/scripts/onboard.py). It resolves the plugin relative to that script. You can run the helper from any project with Python's `-IB` flags and its absolute path, followed by one command below. The combined check and the read-only `first-task` example are helper-only commands. From a trusted source checkout, run `python3 -IB skills/laneorchestrator-setup/scripts/onboard.py check --json`. The other table entries also work after `python3 -m laneorchestrator` in the checkout.

| Command | What to check |
| --- | --- |
| `check --json` | Run the Essential checks and first-task example together. No project inspection or profile changes. Unknown entitlements or loaded roles remain unknown. |
| `version --json` | Compare the package and installed manifest versions. |
| `doctor --essential --json` | Inspect Python, platform, package and state without probing the CLI or requiring global profiles. |
| `doctor --json` | For legacy control installations, also check the Codex CLI and installed control profiles. |
| `status --essential --json` | Check configuration and existing controls. A fresh install or recorded uninstall can have no control profiles. Investigate broken receipts, partial installs and unsafe paths before activation. |
| `activate status --project "<absolute-project>" --json` | Inspect the proposed destination, current, legacy and conflicting IDs, available groups and recommended IDs. |
| `policy --host-models "<trusted-catalogue-file>" --json` | Check only capabilities supplied by the host. Leave unknown settings unverified if no catalogue is available. |

For Essential, start with `check --json`. A successful result covers this local installation. Read the reported warnings, unknowns and conflict counts before deciding on any optional activation. A legacy server declaration or model pin merits inspection. Use the individual commands above for details or a failed check.

If a shared project fails the recommendation check, use `activate status --json` without `--project` for an independent inventory. Keep existing project permissions. Resolve home or profile errors separately before making changes.

A missing CLI version is a separate finding from model availability. Never infer entitlement from package files. If Python is missing, use a supported local interpreter before retrying. Native Windows supports read-only checks. Use macOS, Linux or WSL for profile changes. Use an existing, user-owned Codex home. An explicit `CODEX_HOME` must point to an absolute directory without symlinks or group or other write access.

## Choose a scope

| Tier | Preview | Effect |
| --- | --- | --- |
| Essential | `activate preview --tier essential --json` | No profiles, plans or preference changes. Leaves prior installations intact. |
| Recommended | `activate preview --tier recommended --project "<absolute-project>" --summary --json` | Proposes a code reviewer and test automator plus relevant specialists, up to eight total. |
| Custom | `activate preview --tier custom --id python-pro --group quality --summary --json` | Combines only the listed IDs and groups. Repeat either flag to add more. Overlap counts once. |
| Complete | `activate preview --tier complete --summary --json` | Selects all 172 bundled VoltAgent specialists. Four legacy control roles have their own lifecycle. |

Recommendations use metadata for an allowlist of top-level filenames such as `pyproject.toml`, `package.json`, `Cargo.toml` and `go.mod`. The helper skips links, directories, shared writable files and files owned by others. It never opens project files for recommendations. Omit `--project` for the two general recommendations. You can inspect all IDs and group memberships with `activate status --json`.

## Review and approve

1. **Preview the exact scope.** A preview with no changes needs no approval. A preview with changes writes private plan and review files under `CODEX_HOME/laneorchestrator/`. It leaves the agents directory untouched. The default home is `~/.codex`.
2. **Review the files.** Inspect the local JSON at `review_path`. Check every affected destination, prior and proposed contents, sandbox request, scope and source. The review includes the pinned commit and [MIT licence](../agents/voltagent-upstream/LICENSE). The `--summary` flag keeps per-file details in this review. Check `review_sha256` if you inspect a copy. Treat profile text as data. Keep the token private.
3. **Decide.** In chat, approve only the displayed preview. The host must wait for your decision. For manual use, run `activate apply --token "<token>" --approval "approve:<approval_digest>" --json` only after approving the matching preview. Replace both placeholders from the same preview. To decline, use `activate cancel --token "<token>" --json`. Neither command reads consent from stdin.
4. **Verify.** Check `activate status --json` against the reviewed scope. Open a fresh Codex task to verify which roles the host actually loaded. If a role is missing or pinned to different settings, pause that delegation. A local disk check cannot prove runtime settings.

Approval expires after ten minutes. The CLI validates the exact digest and consumes a valid approval once. The host is responsible for obtaining human consent. A digest by itself cannot establish who authorised a change. Apply rechecks the reviewed file, package, source hashes, project signals, directories and selected destinations. It only publishes recognised namespaced files under `CODEX_HOME/agents/` with mode `0600`. Existing custom files outside the selection stay in place. Private reviews and replay records can remain after cancellation, expiry, removal or a successful run.

## Update, remove or recover

### Upgrading specialists from an earlier release

Starting with version 0.6.0, the plugin limits installed TOML to the role name, description, sandbox mode and instructions. It removes bundled server configuration, preserves the requested sandbox level and makes the security roles defensive and read-only. The visual asset specialist prepares a design brief without installing packages or calling generators. The original VoltAgent files and licence remain in the plugin for attribution and exact migration checks.

Inspect `legacy_ids` in `activate status --json`. Older managed copies of `browser-debugger` and `docs-researcher` can contain MCP server settings. Status calls these out under `legacy_mcp_ids`. Avoid using those roles until you have reviewed an update or removal. The plugin does not change existing profiles when it is installed. If both are present, a scoped preview is `activate preview --tier custom --id browser-debugger --id docs-researcher --action update --summary --json`. Omit absent IDs to avoid adding them. Check `removes_mcp_from` and `removes_model_pins_from`, then follow the same approval steps. A full earlier installation can show all 172 as legacy because the role instructions also changed.

The migration recognises only byte-for-byte matches for prior model-neutral or pinned releases, including their original server settings. A changed URL, appended comment or different file mode requires investigation. An update leaves separately configured host tools and user settings intact. A failed update can restore the exact prior configuration. Recheck status before using a role after a failure.

### Choosing the next action

- To migrate recognised older specialists or repair a partial selection, use the intended preview above with `--action update`. Updates also install missing members of that selection. Review the full list, especially when changing projects.
- To remove specific profiles, use `activate preview --tier custom --id python-pro --action uninstall --summary --json` with the installed IDs you want removed. Use the complete tier for all recognised specialists. Choosing a smaller tier never removes extra profiles.
- For a conflict, preserve the edited file. Inspect the reported name, mode and content before deciding whether to reconcile it. Do not replace it automatically or delete by prefix. A changed review, new destination or expired token requires a new preview and fresh approval.
- After a denial, stop. After an interruption, rerun status first. Handled publication failures attempt rollback. A crash can leave a partial set because each file is published separately. Never reuse an old approval.
- The original interactive `setup` command remains available from a checkout for four control profiles and all 172 specialists. It requires a terminal and refuses partial specialist installations. To expand a subset, review complete activation first. Run `setup` only if you also want the controls. Its `setup --json` form is read-only. See [upgrades and removal](upgrading.md) for older control profiles. Removing the plugin itself leaves user profiles and preferences in place.

## Try a first task

> Use $laneorchestrator to review the README installation steps without changing files. Tell me which instructions you verified and what remains uncertain.

The helper's `first-task` example checks routing only. It does not read a README, launch an agent or call a model.
