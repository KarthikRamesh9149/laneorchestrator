# LaneOrchestrator

**One prompt. 172 specialists. Sometimes the right number of handoffs is zero.**

LaneOrchestrator is a Codex desktop plugin that decides when to work directly, when to split a feature across specialists and when to stop for a fresh independent review. Describe the outcome once. Keep your model, reasoning level and permissions. See what changed and which checks passed.

[![CI](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml)
[![Python 3.9–3.14](https://img.shields.io/badge/Python-3.9--3.14-0B6574.svg)](docs/compatibility.md)
[![Runtime dependencies: 0](https://img.shields.io/badge/runtime%20dependencies-0-0B6574.svg)](docs/compatibility.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-0B6574.svg)](LICENSE)

<p align="center">
  <a href="https://raw.githubusercontent.com/KarthikRamesh9149/laneorchestrator/main/docs/assets/laneorchestrator-product-demo.mp4">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/laneorchestrator-product-demo.png">
      <img src="docs/assets/laneorchestrator-product-demo.gif" alt="LaneOrchestrator launch film. A sorting fix stays with one owner, pagination splits into two files, and a recovery change waits for review." width="100%">
    </picture>
  </a>
</p>

<p align="center"><strong><a href="https://raw.githubusercontent.com/KarthikRamesh9149/laneorchestrator/main/docs/assets/laneorchestrator-product-demo.mp4">Download the 60-second film</a></strong> · <a href="#quickstart">Install</a> · <a href="#measured-results">Benchmarks</a> · <a href="docs/README.md">Docs</a> · <a href="docs/releases/v0.6.4.md">What’s new in v0.6.4</a></p>

**12 projects. 12 first-pass completions. 22 fewer shell commands.** In a [head-to-head with native Codex](#measured-results), the installed skill used **27.74% fewer reported tokens** on JavaScript maintenance work. Both sides ran with GPT-6.3 Astra High selected and passed the same external tests. Most of the difference came from cached input.

## Quickstart

You need Codex with desktop plugin support, a local executor and Python 3.9–3.14. The commands below use Git and the Codex CLI. [Already installed?](docs/upgrading.md) Check the migration notes before updating older specialist profiles.

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.6.4
codex plugin add laneorchestrator@laneorchestrator
```

Open a **new Codex task** in your project. Choose **Set up** if offered. In the CLI, type `$` and pick the installed skill. Some clients show the full names `$laneorchestrator:laneorchestrator-setup` and `$laneorchestrator:laneorchestrator`. These examples use the short names.

**1. Start with Essential.** It leaves global profiles and settings untouched.

> `$laneorchestrator-setup Check this installation. Use Essential and leave my profiles and preferences unchanged.`

**2. Try it without changing a file.**

> `$laneorchestrator Find where this project saves user settings. Could the UI and API changes run in parallel? Show the files, dependencies and tests. Plan only.`

**3. Give it an outcome.** In a project with a settings page, try this.

> `$laneorchestrator Add notification preferences to settings. Save each user's choices and load them on refresh.`

Look for evidence that preferences survive a reload, a failed save is visible and one user cannot change another user's settings. [Walk through the example](docs/examples/normal-feature.md).

<details>
<summary><strong>Activate the bundled specialists</strong></summary>

The catalogue includes 172 bundled specialist agents. No separate Volt download is required. Start with Essential, then ask the setup skill to preview a selection.

> `$laneorchestrator-setup Recommend specialists for this repository. Show the exact files that would change. Wait for approval.`

**Recommended** suggests up to eight specialists from project filenames. **Custom** selects individual IDs or groups. **Complete** selects all 172 specialists. Activated profiles are available to projects sharing that Codex home. Open a fresh task to see which roles loaded. [Review setup and approval](docs/onboarding.md).

</details>

<details>
<summary><strong>Install from a reviewed source checkout</strong></summary>

Use one marketplace source at a time. Check the commit and version before registering your checkout.

```sh
git clone --branch main https://github.com/KarthikRamesh9149/laneorchestrator.git
cd laneorchestrator
git rev-parse HEAD
python3 -m laneorchestrator version --json
codex plugin marketplace add .
codex plugin add laneorchestrator@laneorchestrator
```

Continue with Essential above. The [first-task guide](docs/getting-started.md) covers diagnostics and the optional terminal installer.

</details>

## Measured results

### The installed skill used fewer tokens on all 12 projects

Native Codex and the v0.6.4 skill each started in fresh workspaces with the same request, files and **GPT-6.3 Astra High** settings. Six changes touched one file. Six needed two files to agree. Each editor found its own source, ran checks and inspected the diff. External tests checked the first submission.

| JavaScript maintenance | Native Codex | LaneOrchestrator | Difference |
| --- | ---: | ---: | ---: |
| First-pass and verified completions | 12/12 | **12/12** | Matched |
| Shell commands | 59 | **37** | 22 fewer |
| Reported tokens | 831,272 | **600,650** | 27.74% fewer |
| Summed process time | 437.66 s | **416.58 s** | 4.82% less |
| Estimated standard credits | 33.408 | **32.878** | 1.59% fewer |

The skill took less time on nine projects. The six two-file changes used **29.26% fewer tokens, 9.30% fewer estimated credits and 7.12% less time** in aggregate. The one-file group used **7.14% more estimated credits** despite using fewer tokens. These are small samples.

<details>
<summary><strong>Why tokens and credits tell different stories</strong></summary>

The skill avoided 236,649 cached input tokens while adding 5,239 uncached input and 788 output tokens. Cached input carries a lower rate. The paired 95% interval for token savings was 22.28% to 32.69%. The credit estimate ranged from 15.68% higher to 16.12% lower.

Each side used one measured editor turn per task. Process time includes setup and grading. No separate planner, worker or retry ran. These are summed times across projects. Actual charges and weekly allowance savings remain unknown.

[Inspect the release assets and evidence, including 308 numeric rows across studies](https://github.com/KarthikRamesh9149/laneorchestrator/releases/tag/v0.6.4) · [Understand usage accounting](docs/ledger.md)

</details>

### When your editor already knows the files

The [optional host integration](docs/host-adapter.md#send-approved-sources-with-one-worker) lets a trusted editor supply an approved source snapshot. In a **different set of 12 projects**, both sides received the same files and passed 12/12 on the first submission. With permission to adapt model and effort, LaneOrchestrator kept Astra High for six coupled changes and used Terra Medium for six isolated edits.

| Compared with native Codex | Reported tokens | Estimated credits | Process time |
| --- | ---: | ---: | ---: |
| Native on Astra High throughout | **55.04% fewer** | **48.65% fewer** | **21.29% less** |
| Native using the same model and effort per task | **50.27% fewer** | **23.13% fewer** | **14.41% less** |

These results measure one editor turn per project and include local preparation and grading time. Installing the plugin alone does not supply source files or unlock model changes.

<details>
<summary><strong>Other wins, ties and cases where native Codex did better</strong></summary>

- **One file already open.** In a separate [11-project host study](https://github.com/KarthikRamesh9149/laneorchestrator/releases/tag/v0.6.4), every configuration passed 11/11. Keeping the same owner settings reduced reported tokens by 65.86% on Astra High and 20.52% on Terra Medium. Estimated credits fell 1.77% and 5.37% respectively.
- **Earlier public exercises.** In [adapted v0.6.0 evaluations](reports/v0.6.0/coverage.md), LaneOrchestrator passed 156/164 HumanEval+ tasks against 155 for native Codex and 332/378 MBPP+ tasks against 331. Both gains were one task. LaneOrchestrator used more tokens and time on both suites.
- **Small parallel jobs.** Both workflows passed the functional checks on four Python projects. Each achieved real overlap on only two. LaneOrchestrator used 2.23% more tokens and took 5.44% longer.
- **Standalone puzzles.** On 32 fully graded LiveCodeBench Lite problems, both Astra High workflows solved 30. Native used fewer tokens and less time. A timeout left the comparison incomplete. If you already know exactly what to edit and how to check it, native Codex may be all you need.

[Read the v0.6.4 comparisons and failures](https://github.com/KarthikRamesh9149/laneorchestrator/releases/tag/v0.6.4) · [Earlier installed skill trials](reports/v0.6.3/README.md) · [Astra-led orchestration](reports/2026-12-17-native-comparison.md) · [156 earlier attempts](reports/2026-12-17-native-comparison.csv) · [Benchmark methods](docs/benchmarks.md)

Earlier worker-only measurements exclude the parent conversation.

</details>

## How routing works

LaneOrchestrator uses [routing v3](docs/routing-v3.md) by default. If the scope is unclear, Codex investigates before editing. If it cannot reserve a required review, it stops at diagnosis.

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

| Ask Codex to… | Who owns the work | What to check |
| --- | --- | --- |
| [Fix a README typo](docs/examples/small-change.md) | The current agent | Only the intended text changed |
| [Add project pagination](docs/examples/parallel-specialists.md) | Backend and client specialists can work in separate files once the contract is clear | Invalid cursors, empty results and the last page |
| [Fix duplicate events after a reconnect](docs/examples/high-risk-change.md) | An implementer and a fresh reviewer | A crash between applying an event and saving its position |

[See all three decisions in the film](docs/media-production.md) · [Try the local router without spending credits](docs/routing-v3.md#try-a-decision-without-spending-credits)

**Set a budget before delegating.** The [task ledger](docs/ledger.md) defaults to eight controlled launches, two concurrent workers and one retry per assignment. It reserves space for required checks and shows missing counters. A running call can exceed an estimate. Only the host can enforce an in-flight cap.

## Adaptive model and thinking

**Your selected model and reasoning effort stay in place by default.** All 172 specialists support per-task model and thinking selection where the host allows it. You can unlock either setting independently.

| Say this in your request | What it changes for this task |
| --- | --- |
| “Keep this task economical.” | Economy favours one prepared owner and limits optional handoffs. |
| “Prioritise correctness.” | Quality adds a regression check for behaviour changes. |
| “Finish this quickly.” | Fast looks for independent work that can safely overlap. |
| “Choose the reasoning level only.” | The model stays fixed. Codex can adapt effort for eligible assignments. |

Auto balances the work by default. [Compare modes](docs/operating-modes.md) · [Configure preferences](docs/configuration.md)

<details>
<summary><strong>Model preferences when both settings are unlocked</strong></summary>

| Work | Starting preference | Thinking |
| --- | --- | --- |
| Small, isolated edit | GPT-6 Luna or GPT-6.1 Terra | High |
| Visual investigation | GPT-6.1 Terra | Low for one check, Medium for diagnosis |
| Routine code or interface work | GPT-6.2 Sol or GPT-6.1 Terra | Low for mechanical work, Medium for a feature, High for integration |
| Complex diagnosis or recovery | GPT-6.3 Astra | High or Extra high |
| Independent review | GPT-6.2 Sol or GPT-6.3 Astra | Medium to Extra high, depending on risk |

The host determines availability. [Check compatibility](docs/compatibility.md).

</details>

## Trust, safety, and release evidence

- The desktop plugin provides two skills and local Python helpers. Codex controls execution, permissions and model access. [Privacy](PRIVACY.md) explains which data stays local and what the host may process.
- Profile and configuration changes require a preview, a short-lived bound token and matching approval. Plugin removal leaves managed profiles and settings in place. See [removal and recovery](docs/removal.md).
- The [release workflow](.github/workflows/release.yml) checks the source archives and desktop plugin separately and requests GitHub artifact attestations. Follow [release verification](RELEASING.md) for the exact files.
- Report sensitive issues through the [private security channel](SECURITY.md).

## FAQ

**Do I need to choose a specialist?** No. Describe the outcome. Codex can handle a bounded task directly. A worker needs a compatible role loaded by the host and permission to act. A host role can use a bundled specialist description without installing that profile.

**Can I use the CLI directly?** Yes. From a trusted checkout or resolved plugin root, `orchestrate --v3` returns a decision. Unversioned `orchestrate` keeps schema 2. In an arbitrary workspace, use the installed skill. See [commands](docs/commands.md).

**Does it work on Windows?** Native Windows supports read-only checks. Use WSL for profile or configuration changes.

**Where are the video files?** Get the <a href="docs/assets/laneorchestrator-product-demo.mp4">full MP4</a> or [read the illustrated walkthrough](docs/media-production.md). The [20-second walkthrough](docs/assets/laneorchestrator-demo.gif) shows the earlier workflow.

## Contribute

[Documentation](docs/README.md) · [Contributing](CONTRIBUTING.md) · [Discussions](https://github.com/KarthikRamesh9149/laneorchestrator/discussions) · [Report a bug](https://github.com/KarthikRamesh9149/laneorchestrator/issues/new/choose) · [Changelog](CHANGELOG.md)

[MIT licence](LICENSE) · [VoltAgent attribution and provenance](NOTICE) · [Terms](TERMS.md) · [Support](SUPPORT.md)
