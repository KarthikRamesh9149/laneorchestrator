# Getting started

Install the two LaneOrchestrator skills, check the plugin and try one read-only task. **Essential** works without any global agent profiles. If you already use LaneOrchestrator, follow the [upgrade guide](upgrading.md) first.

## 1. Check prerequisites

- Use a desktop Codex client with a local executor, the Codex CLI with plugin marketplace support, Git and Python 3.9–3.14. The Python helpers use only the standard library.
- Sign in to Codex and open a local project you trust. For delegation, the host must support the requested agent and settings.
- Native Windows supports read-only checks. Use macOS, Linux or WSL for profile and configuration changes. See [compatibility](compatibility.md).

## 2. Install the desktop plugin

Check the [release page](https://github.com/KarthikRamesh9149/laneorchestrator/releases) for the tag and its [verification evidence](../RELEASING.md). For `v0.6.4`, run these commands in a terminal using the same Codex home as your desktop client.

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.6.4
codex plugin add laneorchestrator@laneorchestrator
```

This registers the repository's own marketplace. The desktop package provides skills only. No separate specialist download or system-wide Python installation of LaneOrchestrator is needed. To inspect a development version, use the [local checkout path](#install-from-a-local-checkout) instead.

## 3. Check the installation

Open a **new Codex task** in your project. Choose **Set up** if your client offers it. In Codex CLI, type `$` or open `/skills` to select the installed skill. Pick LaneOrchestrator Setup for installation and LaneOrchestrator for coding. Use the [full installed name](troubleshooting.md#i-cannot-find-set-up-or-either-skill) if your client adds a plugin prefix to the short names below.

> `$laneorchestrator-setup Check this installation. Use Essential and leave my profiles and preferences unchanged.`

Look for matching package and manifest versions, a supported Python interpreter and any conflicts that need attention. Missing optional roles are expected on a clean Essential installation. The setup skill can demonstrate a local routing decision without launching an agent. This example alone tells you nothing about your project's code.

## 4. Try a real task

Start with a repository that has a README.

> `$laneorchestrator Review the installation steps in my README without editing files. Tell me which steps you verified.`

Check that the answer cites the relevant files, distinguishes what Codex inspected from what it ran, and flags any missing prerequisites. A read-only request should leave the project unchanged.

For a first edit in an app with an existing settings page, try this [worked example](examples/normal-feature.md).

> `$laneorchestrator Add notification preferences to settings. Save each user's choices and load them on refresh.`

If the existing API already handles persistence, the current owner can make the change and check defaults, reloads, failed saves and isolation between users. A change to access controls requires capacity for fresh independent review before editing. The final answer should name changed files, checks run, review results and remaining gaps.

## Choose optional specialists

Ask `$laneorchestrator-setup` to show a preview. **Recommended** suggests a reviewer and test automator plus specialists based on top-level filenames, up to eight in all. **Custom** uses the IDs or groups you choose. **Complete** selects all 172 specialists. These choices affect every project using that Codex home.

Read the [exact preview](onboarding.md) before approving. A preview with changes creates private review and plan files. The agents directory changes only after approval. Start another task to check which profiles the host loaded. If you need to undo a change, follow [removal and recovery](removal.md).

Workers inherit your active model and reasoning effort by default. [Auto, Economy, Quality and Fast](operating-modes.md) set the priority for one request. Permission to change each setting is separate.

## Install from a local checkout

Use this alternative for a reviewed development commit. Start in a user-owned directory without symbolic links. Check the revision and version before registering it.

```sh
git clone --branch main https://github.com/KarthikRamesh9149/laneorchestrator.git
cd laneorchestrator
git rev-parse HEAD
python3 -m laneorchestrator version --json
```

After review, register that directory as a local marketplace.

```sh
codex plugin marketplace add .
codex plugin add laneorchestrator@laneorchestrator
```

Keep this checkout for updates and diagnostics. Continue at [step 3](#3-check-the-installation). If the marketplace name is already registered, [switch sources explicitly](upgrading.md#switch-an-existing-installation).

## Direct CLI versus installed skill

In a project, use the installed skills. They resolve the packaged helpers from the skill directory. Run module commands only from a trusted source checkout or the resolved installed plugin root.

```sh
python3 -m laneorchestrator --help
python3 -m laneorchestrator version --json
python3 -m laneorchestrator doctor --essential --json
python3 -m laneorchestrator status --essential --json
python3 -m laneorchestrator voltagent inventory --json
```

The version command reports the package version, manifest version and JSON envelope schema. Essential diagnostics check Python, the package, configuration and paths without probing the Codex CLI or requiring global profiles. Inventory lists the bundled specialists. Use `activate status --json` to inspect local installation state separately from host-loaded roles.

The skill uses [routing v3](routing-v3.md) by default. For an offline assignment card, try the [v3 example](routing-v3.md#try-a-decision-without-spending-credits). Unversioned `orchestrate` still returns a schema-2 scope card for existing integrations.

### Optional terminal setup for 176 profiles

Use the older installer only if you want four control profiles **and** all 172 specialists. For an existing subset, use [reviewed activation](onboarding.md) first. The terminal installer refuses partial specialist sets.

```sh
python3 -m laneorchestrator setup
```

Review the destinations and proposed contents in the named review file. Confirm with `y` or `yes` only after review. Enter cancels. Both input and output must be connected to a real terminal. For an interrupted installation, see [SETUP_PARTIAL recovery](troubleshooting.md#setup-reports-setup_partial).

```sh
python3 -m laneorchestrator doctor --json
python3 -m laneorchestrator setup --json
```

The original `doctor` also checks the Codex CLI and control profile readiness. On supported POSIX systems `setup --json` is read-only and returns `SETUP_INTERACTIVE_REQUIRED` with the interactive command. A non-zero exit is expected for that inspection.

### If a check fails

With the original `doctor --json`, a missing Codex executable produces a `CODEX_CLI` diagnostic. The installed `$laneorchestrator` workflow stops affected work if it cannot establish a required capability. Check the host's model access separately. A direct `route --json` command may still compute a local decision from supplied facts, but it cannot prove host readiness and cannot execute or authorize that route.

See [troubleshooting](troubleshooting.md), [commands](commands.md) and [support](../SUPPORT.md).

## Updates and removal

A marketplace refresh does **not** silently move a pinned installation to another tag. Follow [upgrading](upgrading.md) to switch sources or update earlier specialists.

For [removal](removal.md), ask the setup skill to preview specialist removal while the helper is available. For older controls, also inspect `profiles uninstall preview`. Apply only the changes you approve. Then run `codex plugin remove laneorchestrator@laneorchestrator`. This does not remove LaneOrchestrator-managed profiles or configuration. If the marketplace is no longer needed by any plugin, run `codex plugin marketplace remove laneorchestrator`.
