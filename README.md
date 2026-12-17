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

[Install](#quickstart) · [See the results](#measured-results) · [Read the docs](docs/README.md) · [What changed in v0.6.2](docs/releases/v0.6.2.md)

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

Check the [release assets and evidence](https://github.com/KarthikRamesh9149/laneorchestrator/releases) for `v0.6.2`. Register the repository's marketplace and install the plugin.

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.6.2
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

[Five workflows on 28 projects](docs/releases/v0.6.1.md#what-do-the-comparisons-show) show why **fewer tokens and lower estimated usage can diverge**. In both fresh sets the v0.6.1 candidate skill and native Codex passed all eight projects at GPT-6.3 Astra High through the Codex CLI. The table compares the skill with native Codex per verified task.

| Fresh sample | Reported tokens | Estimated credits | Elapsed time |
| --- | ---: | ---: | ---: |
| Python | 43.64% fewer | 20.37% more | 3.62% faster |
| JavaScript | 27.69% fewer | 4.57% fewer | 3.22% slower |

Native reused more cached input in Python. You can now [check what a cache miss would cost](docs/ledger.md#estimate-before-dispatch) with your own counters and rates. Both 95% time intervals include a slowdown. The v0.6.0 development sample also had one missed task. [See every attempt, interval and failure](docs/releases/v0.6.1.md#recorded-attempts).

An [optional editor integration](docs/releases/v0.6.1.md#can-a-client-balance-time-and-usage) also passed **12/12 new JavaScript projects**, as did native Codex with the same source. It used 54.54% fewer reported tokens, 33.09% fewer estimated credits and 2.29% less time. The client could change model and effort on self-contained work. Native was faster and used fewer estimated credits on the shared-contract group. Both overall estimates for time and credits remain uncertain.

For earlier builds, see [interactive runs](reports/v0.6.0/interactive.md), [prepared inputs](docs/evaluation-0.6.0.md) and the [Astra-led orchestration study](reports/2026-12-17-native-comparison.md). Earlier worker-only measurements exclude the parent conversation. Actual charges and weekly allowance savings remain unknown.

Results vary. A larger fixed-setting validation accepted 114 of 121 for LaneOrchestrator and 117 for native Codex. [Review the evidence across 1,101 tasks](reports/v0.6.0/README.md), including failures, earlier candidates and the limits of each comparison.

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
