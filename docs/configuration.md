# Configuration

LaneOrchestrator starts with built-in role defaults and does not require a configuration file. When configuration is present, it is a schema-versioned JSON document under the Codex state directory. `CODEX_HOME`, when set, must name an absolute, resolved, user-owned, non-symlink directory; otherwise Codex's normal home is used.

The logical roles are `router`, `small_task_executor`, `main_implementer`, and `independent_reviewer`. Configuration schema 2 stores role preferences and a `preset`. Existing schema-1 files remain readable. The next reviewed update writes schema 2 and preserves explicit role values.

The v0.5.0 skill uses [routing v3](routing-v3.md) with any preset. The `selected` preset requires a v3 session and locks both fields to the active pair. Before returning to the historical `v0.3.0` workflow, use a reviewed configuration change to restore a supported preset such as `astra-adaptive`, `all-astra` or `manual`.

In v3 the active model and thinking level are locked by default. Session flags `adapt_model` and `adapt_effort` permit changes independently when authorised. For unlocked fields, `astra-adaptive` uses assignment preferences and `manual` uses configured role values unless an explicit choice applies. `all-astra` requires an Astra model and respects effort locks. A conflicting lock or unsupported pair cannot be overridden by a profile.

## Safe change workflow

1. Create a `configure preview` with one or more `--set ROLE.FIELD=VALUE` settings.
2. Inspect the proposed destination, actual before/proposed values, content hash, and changed settings.
3. If and only if the preview is correct, supply its exact unexpired bound token and its matching `approve:<approval_digest>` value to `configure apply`.
4. Run `status --json` to confirm the resulting state.

Do not place credentials, tokens, or private paths in configuration. Unknown fields, duplicate keys, control characters, secret-shaped keys, and oversized values are rejected.

## Profiles

Managed profile content does not embed model or thinking preferences. Changing those preferences therefore requires no regeneration. Receipt configuration hashes record historical installation provenance; profile content hashes and ownership continue to detect actual drift. Core profile updates support recognized 0.2.x receipts and preserve exact prior content in private backups.

The specialist pack supports `voltagent update` and `voltagent uninstall`, each with `preview` and `apply` phases. Update recognizes only the exact previously shipped Terra/high pack or the current dynamic pack. A mixture of those known states, including missing targets after interruption, can be recovered with a new reviewed update. Unknown or user-edited content is refused. Uninstall removes only recognized namespaced content. A partial operation never authorizes deleting foreign files.


The four bundled profiles are managed separately from plugin registration. Lifecycle actions are `install`, `update`, `adopt`, and `uninstall`; every action has the same preview-before-apply boundary. A collision, symbolic link, unsafe parent, receipt drift, or changed preview state is refused rather than overwritten.

Plugin removal only removes the registration and cached plugin files. It does not remove profiles or configuration. To recover from a profile conflict, compare the existing file with the bundled profile, reconcile it deliberately, and request a new preview. Do not reuse an earlier token.

See [commands](commands.md) for the exact interface and [security model](security-model.md) for filesystem limitations.
