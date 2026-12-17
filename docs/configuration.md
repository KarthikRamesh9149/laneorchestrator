# Configuration

A new installation works without a configuration file. For a one-off priority, use [Auto, Economy, Quality or Fast](operating-modes.md) in your request. A priority leaves saved preferences and profile files unchanged.

## Saved preferences

LaneOrchestrator reads versioned JSON under the `laneorchestrator` directory in the active Codex home. The default home is `~/.codex`. An explicit `CODEX_HOME` must be an absolute, resolved, user-owned, non-symlink directory without group or other write access.

Schema 2 stores a preset and preferences for `router`, `small_task_executor`, `main_implementer` and `independent_reviewer`. The next reviewed update to a schema-1 configuration writes schema 2 and preserves explicit role values.

The v0.6.3 skill uses [routing v3](routing-v3.md) with every preset. Workers and reviewers inherit both active settings by default. The host can supply `adapt_model` and `adapt_effort` separately when authorised. Host restrictions still apply.

| Preset | Effect on new assignments |
| --- | --- |
| `astra-adaptive` | Use the task priority and type of work for unlocked fields. |
| `selected` | Lock both fields to the current session. Requires v3. |
| `manual` | Use the configured role value for each unlocked field unless an explicit compatible choice applies. |
| `all-astra` | Require an Astra model and respect effort locks. A conflicting model lock blocks that assignment. |

An unavailable exact pair requires reassessment. A profile cannot override the user's choice. Before returning to a schema-2 workflow, replace a v3-only `selected` preset with a supported alternative.

## Safe change workflow

Run these command fragments after `python3 -m laneorchestrator` from the trusted source or installed plugin root.

1. Create a preview using `configure preview --set preset=all-astra --json` or one or more `--set ROLE.FIELD=VALUE` options.
2. Read the destination, current and proposed values, content hash and changed settings. Keep credentials, tokens and private paths out of configuration.
3. If you approve the exact proposal, use `configure apply --token "<token>" --approval "approve:<approval_digest>" --json` with values from the same unexpired preview.
4. Run `status --json` to confirm the saved state. Refresh decisions made against the previous configuration.

Unknown fields, duplicate keys, control characters, secret-shaped keys and oversized values are rejected.

## Profiles

Current generated profiles carry no fixed model or reasoning effort. Preference changes need no regeneration. Control receipts record the configuration hash at installation. Profile contents, ownership and receipt checks still detect drift.

- [Optional specialist activation](onboarding.md) supports Recommended, Custom and Complete scopes. The update action also fills missing members of the selected scope. A smaller selection leaves other profiles untouched.
- The older `voltagent` lifecycle manages the full pack. Updates recognise exact older pinned and model-neutral profiles, current contents and known partial states. The templates introduced in v0.6.0 keep role instructions within the assigned authority and omit earlier server declarations.
- The four controls have a separate `profiles` lifecycle with `install`, `update`, `adopt` and `uninstall`. Updates preserve recognised earlier contents in private backups. Follow [upgrading](upgrading.md) for older receipts.

Preserve user-edited profiles when a preview reports a conflict. A symbolic link, unsafe parent, changed destination or receipt mismatch needs investigation before a new preview. Plugin removal leaves managed profiles and configuration in place. See [removal and recovery](removal.md), [commands](commands.md) and [filesystem limitations](security-model.md).
