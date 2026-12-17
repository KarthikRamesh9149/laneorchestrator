# LaneOrchestrator

> **Astra-led orchestration for Codex with 172 bundled specialist agents.**

[![CI](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml)
[![Python 3.9–3.14](https://img.shields.io/badge/Python-3.9--3.14-blue.svg)](docs/compatibility.md)
[![Runtime dependencies: 0](https://img.shields.io/badge/runtime%20dependencies-0-blue.svg)](docs/compatibility.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Give Codex the outcome. LaneOrchestrator decides how much help the task needs.** A typo stays with one agent. A feature can split between an API specialist and a frontend specialist. A payment change needs a fresh reviewer before handoff.

[Install](#quickstart) · [See the results](#measured-results) · [Read the docs](docs/README.md) · [What changed in v0.5.0](docs/releases/v0.5.0.md)

> `$laneorchestrator Add notification preferences to settings. Save each user's choices and load them on refresh.`

The coordinator reads the relevant code, decides who owns each change and checks the result. Workers inherit your model and thinking level unless you allow changes. You can see what ran, which checks passed and what still needs attention.

<p align="center">
  <a href="docs/assets/laneorchestrator-product-demo.mp4">
    <img src="docs/assets/laneorchestrator-product-demo.gif" alt="Three example Codex workflows showing direct work, specialist implementation and independent review" width="840">
  </a>
</p>

<p align="center"><a href="docs/assets/laneorchestrator-product-demo.mp4">Watch the 78-second demo</a> · Desktop and CLI recreations from v0.3.0 · <a href="docs/examples/normal-feature.md">Current walkthrough</a></p>

## Quickstart

Use Git, Python 3.9–3.14 and a Codex client with plugin support. Setup runs on macOS, Linux or WSL. For an existing installation, see [upgrading](docs/upgrading.md).

```sh
git clone --branch main https://github.com/KarthikRamesh9149/laneorchestrator.git
cd laneorchestrator
python3 -m laneorchestrator version --json
codex plugin marketplace add .
codex plugin add laneorchestrator@laneorchestrator
python3 -m laneorchestrator setup
```

Review the proposed files before confirming. Open a **new Codex task** in your project and start your request with `$laneorchestrator`. The [first-task guide](docs/getting-started.md) covers readiness checks and [troubleshooting](docs/troubleshooting.md).

<details>
<summary>Activate the bundled specialists separately or pin a release</summary>

Guided setup previews four control profiles and 172 specialists. No separate Volt download is required. To install only the control profiles or manage specialists later, use the [profile commands](docs/commands.md#mutating-commands). For a pinned installation, check the [release assets and evidence](https://github.com/KarthikRamesh9149/laneorchestrator/releases) and follow the [tag instructions](docs/upgrading.md#choose-a-source).

</details>

## Measured results

The v0.5.0 coordinator routes once and hands each specialist a short brief. The earlier design repeated the full skill inside every worker and used **16.9% more tokens** than native Codex in its trial.

In the revised trials, both workflows used GPT-6.3 Astra at matching thinking levels. Each row compares the same tasks against native Codex.

| Experiment | Verified per side | Reported tokens | Estimated credits | Time |
| --- | ---: | ---: | ---: | ---: |
| Eight package edits, two run orders | 16/16 | −36.7% | −9.9% | −14.3% |
| Three specialist tasks, five thinking levels | 15/15 | −38.3% | −24.4% | −29.8% |
| HumanEval and Aider Polyglot subsets, first attempts | 15/16 | −19.8% | −17.4% | −19.5% |

Both workflows fixed the same public exercise after one correction. Worker measurements include local routing and exclude the parent conversation. Credit estimates use standard rates. Actual weekly allowance savings remain unknown.

[Read the full comparison](reports/2026-12-17-native-comparison.md) · [Inspect all 156 attempts](reports/2026-12-17-native-comparison.csv) · [Explore the benchmarks](docs/benchmarks.md)

## How routing works

LaneOrchestrator uses [routing v3](docs/routing-v3.md) by default. The coordinator keeps straightforward work local and delegates when separate ownership helps.

```mermaid
flowchart TD
    A["1 · ASSESS<br/>Assesses scope, complexity, and risk"] --> B{"2 · SELECT<br/>Who owns the change?"}
    B -->|"One owner"| C["Current agent"]
    B -->|"Separate scopes"| D["Specialists with a focused brief"]
    C --> E["3 · EXECUTE<br/>Reserve any required review, then implement"]
    D --> E
    E --> F["4 · VERIFY<br/>Run checks and review the final diff"]
    classDef owner fill:#ccfbf1,stroke:#0d9488,color:#134e4a
    classDef decision fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef verify fill:#dcfce7,stroke:#15803d,color:#14532d
    class C,D owner
    class B decision
    class F verify
```

## What it does and how the agents work together

| Task | How Codex handles it |
| --- | --- |
| [Fix a README typo](docs/examples/small-change.md) | One owner makes the edit and checks the diff. |
| [Save notification preferences](docs/examples/normal-feature.md) | Verify defaults, failed saves and reloads against the existing API. |
| [Add pagination to a client and API](docs/examples/parallel-specialists.md) | Agree on the contract, assign separate files and verify the integration. |
| [Recover an event stream](docs/examples/high-risk-change.md) | Reserve a fresh independent review before editing. Recheck any changed diff. |

The [task ledger](docs/ledger.md) tracks launches, concurrency, retries and reported usage. Its defaults allow eight controlled launches, two concurrent workers and one retry per assignment. A call already in progress can exceed a limit.

## Adaptive model and thinking

All 172 specialists support per-task model and thinking selection. With your session locked to GPT-6.3 Astra Medium, a Python specialist keeps those settings. When you allow adaptation, the coordinator checks each choice against the host.

| Work | Starting preference when unlocked | Thinking |
| --- | --- | --- |
| Small, isolated edit | GPT-6 Luna or GPT-6.1 Terra | High |
| Visual investigation | GPT-6.1 Terra | Low for one check, Medium for diagnosis |
| Routine implementation | GPT-6.2 Sol or GPT-6.1 Terra | Low for mechanical changes, Medium for a feature, High for integration |
| Complex diagnosis or recovery | GPT-6.3 Astra | High or Extra high |
| Independent review | GPT-6.2 Sol or GPT-6.3 Astra | Medium to Extra high, depending on risk |

[Configure model preferences](docs/configuration.md) · [Explore the specialist catalogue](docs/commands.md#read-only-commands) · [Check host compatibility](docs/compatibility.md)

## Trust, safety, and release evidence

- Each specialist receives assigned paths and checks. The host enforces permissions. Untrusted metadata cannot grant access or waive review.
- Configuration and profile changes require a preview, a short-lived bound token and matching approval. Plugin removal leaves managed profiles and configuration in place.
- The [release workflow](.github/workflows/release.yml) builds archives, checks their contents and issues GitHub artifact attestations. See [release verification](RELEASING.md) and the [security model](docs/security-model.md).
- Report sensitive issues through the [private security channel](SECURITY.md).

## FAQ

**Do I have to name an agent or model?** No. Describe the outcome. If a requested setting is unavailable, the coordinator reassesses the task. If mandatory review is unavailable, it stops before editing.

**Can I use the CLI directly?** Yes. From a source checkout or resolved installed plugin root, use `orchestrate --v3` for an assignment card. Unversioned `orchestrate` keeps schema 2. In an arbitrary workspace, use the installed skill. See the [command reference](docs/commands.md).

**Does it work on Windows?** Native Windows supports read-only commands. Use WSL for setup and profile changes.

**How do I update or remove it?** Follow the [upgrade and removal guide](docs/upgrading.md). The v0.4.0 profile templates still work with v0.5.0.

**Looking for the original demo?** The [20-second walkthrough](docs/assets/laneorchestrator-demo.gif) shows the earlier workflow. See [how the demos were made](docs/media-production.md).

## Contribute

[Documentation](docs/README.md) · [Contributing](CONTRIBUTING.md) · [Discussions](https://github.com/KarthikRamesh9149/laneorchestrator/discussions) · [Report a bug](https://github.com/KarthikRamesh9149/laneorchestrator/issues/new/choose) · [Changelog](CHANGELOG.md)

[MIT licence](LICENSE) · [VoltAgent attribution and provenance](NOTICE)
