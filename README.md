<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
  <img align="right" src="assets/logo.png" width="72" height="72" alt="">
</picture>

# LaneOrchestrator

> **A Codex desktop plugin that helps decide who edits your code and who checks it.**

[![CI](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml)
[![Python 3.9–3.14](https://img.shields.io/badge/Python-3.9--3.14-blue.svg)](docs/compatibility.md)
[![Runtime dependencies: 0](https://img.shields.io/badge/runtime%20dependencies-0-blue.svg)](docs/compatibility.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A typo stays with one owner. A report filter can split between API and frontend specialists. A change to payment retries needs a fresh independent review. LaneOrchestrator checks the scope, available agents and budget before proposing a handoff.

[Install](#quickstart) · [See the results](#measured-results) · [Read the docs](docs/README.md) · [What changed in v0.6.1](docs/releases/v0.6.1.md)

> `$laneorchestrator Add notification preferences to settings. Save each user's choices and load them on refresh.`

Codex inspects the project, makes authorised changes and reports which checks ran. Workers inherit your selected model and reasoning effort by default. You can start without installing any of the 172 bundled specialist agents.

<p align="center">
  <a href="docs/assets/laneorchestrator-product-demo.mp4">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/laneorchestrator-product-demo.png">
      <img src="docs/assets/laneorchestrator-product-demo.gif" alt="Demo of independent review for stream recovery, parallel work on a report filter and a one-line README fix" width="840">
    </picture>
  </a>
</p>

<p align="center"><a href="docs/assets/laneorchestrator-product-demo.mp4">Watch the 78-second film</a> · Silent desktop and CLI re-creations · <a href="docs/media-production.md">Read the walkthrough</a></p>

## Quickstart

Use Codex desktop with plugin support, a local executor and Python 3.9–3.14. The commands below use Git and the Codex CLI. Already installed? [Review the specialist updates](docs/upgrading.md) for older profiles, including two that could declare MCP servers.

Check the [release assets and evidence](https://github.com/KarthikRamesh9149/laneorchestrator/releases) for `v0.6.1`. Register the repository's marketplace and install the plugin.

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.6.1
codex plugin add laneorchestrator@laneorchestrator
```

Open a **new Codex task** in your project. Choose **Set up** if offered, or ask directly.

> `$laneorchestrator-setup Check this installation. Use Essential and leave my profiles and preferences unchanged.`

Then try a read-only task.

> `$laneorchestrator Review the installation steps in my README without editing files. Tell me which steps you verified.`

<details>
<summary>Activate the bundled specialists</summary>

**Essential** leaves global profiles and settings untouched. **Recommended** suggests up to eight specialists using project filenames. **Custom** lets you choose IDs or groups. **Complete** selects all 172 specialists. No separate Volt download is required.

Ask `$laneorchestrator-setup` for a preview. Review the exact files before approving. Activated profiles are available across projects sharing that Codex home. Open a fresh task to check which roles Codex loaded. See [setup and approval](docs/onboarding.md).

</details>

<details>
<summary>Install from a reviewed source checkout</summary>

Use this alternative for development or before a tag is available. Check the commit and version before adding the local marketplace. Use only one source at a time.

```sh
git clone --branch main https://github.com/KarthikRamesh9149/laneorchestrator.git
cd laneorchestrator
git rev-parse HEAD
python3 -m laneorchestrator version --json
codex plugin marketplace add .
codex plugin add laneorchestrator@laneorchestrator
```

Continue with Essential above. The [first-task guide](docs/getting-started.md) also covers diagnostics and the optional terminal installer for four control profiles and all 172 specialists.

</details>

## Measured results

For one small change, start with the current owner. If you already have a local client with permission to share one or two source files, try the [scoped handoff example](docs/host-adapter.md#send-approved-sources-with-one-worker). It is a source archive example. A normal plugin install never sends a file through it.

With v0.6.0 on [eight fresh maintenance tasks](reports/v0.6.0/validation-n.md) with GPT-6.3 Astra High, **both workflows passed all eight functional and workflow checks**. LaneOrchestrator used 25.14% fewer reported tokens and 8.07% less total process time. Of the 91,381 fewer tokens, 91,331 were cached input. Estimated standard credits fell 5.35%, with savings on four tasks. Actual charges were unavailable.

In an [earlier eight-task comparison with a coordinator and a worker](reports/v0.6.0/economy-i.md), both passed all eight. With permission to change the worker’s model and reasoning, Economy used 39.4% fewer estimated credits, 0.25% more tokens and 7.5% less time. On [six earlier single-owner edits](reports/v0.6.0/direct-i.md), estimated credits rose 24.5%. [Compare all the interactive runs](reports/v0.6.0/interactive.md).

[Economy on 12 prepared tasks](docs/evaluation-0.6.0.md) matched native Astra High on all 12 while using 2.5% more tokens. With permission to change model and reasoning, it cut elapsed time by 29.5% and estimated standard credits by 79.7%. The comparison starts with the relevant files already selected.

Results vary. A larger fixed-setting validation accepted 114 of 121 for LaneOrchestrator and 117 for native Codex. [Review the evidence across 1,101 tasks](reports/v0.6.0/README.md), including failures, earlier candidates and the limits of each comparison.

The earlier **v0.5.0 comparison** tested Astra-led orchestration against native Codex. Each pair used GPT-6.3 Astra at the same reasoning effort. Both workflows solved 15 of 16 public exercises on the first attempt and fixed the same failure on the next attempt. The focused specialist brief used 19.8% fewer reported tokens on those first attempts. An earlier design that repeated the full skill in each worker used 16.9% more tokens in a separate trial.

Worker measurements include local routing and exclude the parent conversation. Actual weekly allowance savings remain unknown.

[Read the earlier comparison](reports/2026-12-17-native-comparison.md) · [Inspect all 156 attempts](reports/2026-12-17-native-comparison.csv) · [Explore the benchmarks](docs/benchmarks.md)

## How routing works

LaneOrchestrator uses [routing v3](docs/routing-v3.md) by default. Unknown scope calls for read-only investigation. When required review cannot be reserved, implementation stops.

```mermaid
flowchart TD
    A["1 · ASSESS<br/>Assesses scope, complexity, and risk"] --> B{"2 · SELECT<br/>Who owns the change?"}
    B -->|"One owner"| C["Current agent"]
    B -->|"Separate scopes"| D["Specialists with a focused brief"]
    C --> E["3 · EXECUTE<br/>Reserve any required review, then implement"]
    D --> E
    E --> F["4 · VERIFY<br/>Run checks and review the final diff"]
    classDef owner fill:#ccfbf1,stroke:#0d9488,color:#134e4a
    classDef decision fill:#e0f2fe,stroke:#0369a1,color:#0c4a6e
    classDef verify fill:#dcfce7,stroke:#15803d,color:#14532d
    class C,D owner
    class B decision
    class F verify
```

## What it does and how the agents work together

| Task | How Codex handles it |
| --- | --- |
| [Fix a README typo](docs/examples/small-change.md) | One owner makes the edit and checks the diff. |
| [Save notification preferences](docs/examples/normal-feature.md) | Check defaults, failed saves, reloads and isolation between users. |
| [Add pagination to a client and API](docs/examples/parallel-specialists.md) | Agree on the contract, assign separate files and verify the integration. |
| [Recover an event stream](docs/examples/high-risk-change.md) | Reserve review before editing. Give a fresh reviewer the verified diff and checks. |

The [task ledger](docs/ledger.md) defaults to eight controlled launches, two concurrent workers and one retry per assignment. It separates estimates, reported usage and missing evidence. A call already in progress can exceed its estimate. Only the host can enforce an in-flight cap.

## Adaptive model and thinking

[Auto, Economy, Quality and Fast](docs/operating-modes.md) set a priority for one task. Auto is the default. Try “Prioritise correctness” to add a regression check for a behaviour change. Each setting stays locked unless you separately allow a change. For example, “Let LaneOrchestrator choose only the reasoning level” keeps your model fixed.

All 172 specialists support per-task model and thinking selection. With both fields unlocked, Auto starts from these preferences where the host supports them.

| Work | Starting preference | Thinking |
| --- | --- | --- |
| Small, isolated edit | GPT-6 Luna or GPT-6.1 Terra | High |
| Visual investigation | GPT-6.1 Terra | Low for one check, Medium for diagnosis |
| Routine code or interface work | GPT-6.2 Sol or GPT-6.1 Terra | Low for mechanical work, Medium for a feature, High for integration |
| Complex diagnosis or recovery | GPT-6.3 Astra | High or Extra high |
| Independent review | GPT-6.2 Sol or GPT-6.3 Astra | Medium to Extra high, depending on risk |

[Configure preferences](docs/configuration.md) · [Inspect available roles](docs/onboarding.md) · [Check compatibility](docs/compatibility.md)

## Trust, safety, and release evidence

- The desktop plugin provides two skills and local Python helpers. Codex controls execution, permissions and model access. [Privacy](PRIVACY.md) explains which data stays local and what the host may process.
- Profile and configuration changes require a preview, a short-lived bound token and matching approval. Plugin removal leaves managed profiles and settings in place. See [removal and recovery](docs/removal.md).
- The [release workflow](.github/workflows/release.yml) checks the source archives and desktop plugin separately and requests GitHub artifact attestations. Follow [release verification](RELEASING.md) for the exact files.
- Report sensitive issues through the [private security channel](SECURITY.md).

## FAQ

**Do I need to choose a specialist?** No. Describe the outcome. Codex can handle a bounded task directly. A worker needs a compatible role loaded by the host and permission to act. A host role can use a bundled specialist description without installing that profile.

**Can I use the CLI directly?** Yes. From a trusted checkout or resolved plugin root, `orchestrate --v3` returns a decision. Unversioned `orchestrate` keeps schema 2. In an arbitrary workspace, use the installed skill. See [commands](docs/commands.md).

**Does it work on Windows?** Native Windows supports read-only checks. Use WSL for profile or configuration changes.

**Where is the original demo?** The [20-second walkthrough](docs/assets/laneorchestrator-demo.gif) shows the earlier workflow.

## Contribute

[Documentation](docs/README.md) · [Contributing](CONTRIBUTING.md) · [Discussions](https://github.com/KarthikRamesh9149/laneorchestrator/discussions) · [Report a bug](https://github.com/KarthikRamesh9149/laneorchestrator/issues/new/choose) · [Changelog](CHANGELOG.md)

[MIT licence](LICENSE) · [VoltAgent attribution and provenance](NOTICE) · [Terms](TERMS.md) · [Support](SUPPORT.md)
