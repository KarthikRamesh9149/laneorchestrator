# Troubleshooting

Start in a new Codex task. Ask `$laneorchestrator-setup` to inspect the installation without changing profiles. For manual checks, append the command fragments below to `python3 -m laneorchestrator` from a trusted source checkout or resolved installed plugin root.

## I cannot find Set up or either skill

Check that the plugin is installed and enabled in the Codex home used by this desktop client. Confirm that the local executor has a supported Python interpreter. If another marketplace already uses the same name, follow [switching sources](upgrading.md#switch-an-existing-installation) and open a fresh task.

Use the [skill picker](https://developers.openai.com/codex/skills/) to select the installed entry. In Codex CLI, open `/skills` or type `$`. If the list includes the plugin prefix, choose `$laneorchestrator:laneorchestrator-setup` for setup or `$laneorchestrator:laneorchestrator` for coding. A short name pasted as plain text can miss the installed skill. Check which skill the host attached before relying on its answer.

## I installed it but do not see v3

The v0.6.4 coding skill uses routing v3 by default. For a direct integration, pass `orchestrate --v3` to request a schema-3 assignment card. The outer CLI envelope remains schema 1. Unversioned `orchestrate` returns a schema-2 scope card.

Check `version --json` in the installed plugin root. The historical `v0.3.0` tag predates v3. Follow [upgrading](upgrading.md) and open a fresh task to reload the skills.

## Python says no module named laneorchestrator

The marketplace installs the plugin into the client cache. Use the installed skills in your project. For a manual command, move to the trusted package root and try `doctor --essential --json`. If you use the standalone setup helper by absolute path, run the installed copy with Python's `-IB` flags. See [setup](onboarding.md).

## A command cannot safely read configuration

Keep your current Codex home. A restricted session may allow access to the project but deny access to your settings. On systems with directory search descriptors, the reader can traverse checked parent directories without listing their contents. It still needs to read the settings directory if it exists.

If the error persists, pause edits. Check that your intended Codex home is available to the current session. A linked path or an unsafe owner or mode also causes refusal. Run the Essential diagnostic from a trusted session with access to that same home. Do not point at an empty home to skip project or user settings.

## The original doctor reports missing controls or Codex

The original `doctor --json` checks the Codex CLI and control profiles. `CODEX_CLI` means the version probe failed or could not find an executable. Inspect the diagnostic and the environment of the terminal running that command. Check the host's model availability separately.

For Essential, use `doctor --essential --json`. It skips the CLI probe and global profile checks. Missing optional controls alone need no installation. Preserve refusals for unsafe paths, invalid settings or damaged bundled files. A successful Essential check cannot establish delegation or reviewer availability.

## Recommended suggests only two roles

The default suggestions are a code reviewer and test automator. Supply the intended absolute project path to `activate status --project PATH --json`. Recommendations look only for selected top-level filenames with safe metadata. Nested project files and symbolic links do not contribute. Select explicit IDs or groups with Custom if needed.

## A required profile is missing or unknown

Check `activate status --json` for specialist IDs and `status --json` for controls. Open a fresh task to inspect loaded roles. If a specialist is needed, review [optional activation](onboarding.md) before approving changes. A verified host role can also use a bundled specialist description. A mandatory independent review still needs a separate, eligible reviewer and available capacity.

## A profile preview reports a conflict or drift

Preserve the existing file. Compare its ownership, mode and contents with the reviewed proposal. Symbolic links, unsafe parents, non-regular files and receipt drift require investigation. A changed destination or expired preview needs a fresh review. Never overwrite custom content to clear a warning.

Exact older pinned and v0.5.0 neutral specialists can use an explicit [update](upgrading.md). Choose only the intended IDs because updates also install missing members. After interruption, check the actual state before retrying.

## Setup requires a terminal

The two skills work without running the combined installer. Use `python3 -m laneorchestrator setup` only for four controls and all 172 specialists. It requires both input and output to be TTYs on macOS, Linux or WSL. Only `y` or `yes` confirms the combined preview. Piped and redirected input are refused.

The read-only `python3 -m laneorchestrator setup --json` returns `SETUP_INTERACTIVE_REQUIRED` on supported platforms. For an existing subset of specialists, use [activation](onboarding.md) to preview the intended changes first.

## Setup reports `SETUP_PARTIAL`

The control stage succeeded and the specialist stage could not finish. Inspect `status --json` and `activate status --json` for collisions, drift or incomplete files. Preserve unrelated profiles. Resolve the cause and review the remaining changes before resuming. The combined installer can resume after controls when the specialist stage is still empty. A partial pack needs a reviewed update.

## The host selects Astra but launches another model

Check the loaded role for `model` or `model_reasoning_effort` pins. Compare requested, accepted and observed settings in the [task report](ledger.md#read-the-task-report). An old profile may need [migration](upgrading.md) and a host reload. Pause affected work if settings conflict. Report unknown settings as unknown when the host provides no observation.

## A priority appears to have no effect

A [mode](operating-modes.md) applies to one request. Model and effort locks are independent, and a mode grants no permission to change them. A single wording fix can stay with one owner in every mode. A consequential implementation always needs capacity for independent review.

## The CLI reports a pending decision

Unversioned `orchestrate` waits for an Astra decision. The v3 planner reports `not_dispatched` even with complete assignments. Both leave execution to the host. If the route is blocked, inspect the missing requirement before proceeding.

## A v3 card cannot be used for dispatch

Confirm the task ID, session, effective permissions, capability catalogue, profile bindings and configuration. Rebuild the card after five minutes or when any input changes. Repeat any direct permission instruction at selection or pass the same effective permissions in the trusted session.

If a launch may already have been reserved, inspect `usage status --task ID --json`. Reconcile the original launch with the host before retrying. Keep the task ID, limits, spent calls and review holds. See [ledger recovery](ledger.md).

## A route pauses

Investigate unclear scope without editing. For a required review, verify that the host can provide a fresh reviewer, sufficient isolation and a review reservation. Check missing usage counters, unresolved launches and exhausted retry limits before attempting more work. An unavailable explicit setting needs reassessment.

## Native Windows cannot apply a profile or configuration change

Use WSL for profile and configuration changes. Native Windows supports Essential diagnostics, inventory, local catalogue reports and routing from scope facts. Use WSL for file-backed dispatch and ledger operations. Confirm the intended Codex client sees the same home and files. See [compatibility](compatibility.md).

## `CODEX_HOME` is rejected

Use an absolute, resolved, user-owned, non-symlink directory without group or other write access. Confirm the intended home before making any changes. Rerun the read-only `status --json` check and request a fresh preview if needed.

## Capability results are empty or incomplete

Use clear objective terms and verified stack context. Inspect warnings for skipped roots, symbolic links and resource limits. Discovery is bounded and cannot install an agent or grant permission.

For reproducible problems, see [support](../SUPPORT.md). Redact secrets, tokens, local paths and repository content. Report vulnerabilities through [the private channel](../SECURITY.md).

## A source excerpt is incomplete

Both `--focus` and `--focus-symbol` read up to 1 MiB of UTF-8 text from standard input. Check the option named in the error message. Use an authorised, non-sensitive regular file. A view can stop at 6,000 characters or omit supporting definitions. Check the indicated lines, adjacent code and callers before making assumptions. If the name appears many times, try the [definition view](routing-v3.md#read-source-during-a-decision).
