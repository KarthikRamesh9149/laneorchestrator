<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img src="assets/logo.png" width="36" alt="">
  </picture>
  LaneOrchestrator
</h1>

<p align="center">
  <strong>Save your tokens for the next feature.</strong>
</p>

<p align="center">
  Tell Codex what to build. This open-source plugin picks from 172 specialists,<br>
  keeps small fixes with one agent and checks the finished work.
</p>

<p align="center">
  <strong><a href="#quickstart">Install in two commands</a></strong> &nbsp; · &nbsp;
  <a href="#measured-results">See the numbers</a> &nbsp; · &nbsp;
  <a href="docs/README.md">Read the docs</a>
</p>

https://github.com/user-attachments/assets/25311432-3eb9-4843-8c53-8759cbc9c2e8

<p align="center">
  <a href="docs/media-production.md">One last feature</a> · 30 seconds ·
  <a href="docs/media-production.md#transcript">Transcript</a> ·
  <a href="https://raw.githubusercontent.com/KarthikRamesh9149/laneorchestrator/main/docs/assets/laneorchestrator-product-demo.mp4">Download MP4</a>
</p>

**12 projects. 12 first-try passes. [27.74% fewer reported tokens](#measured-results).** Native Codex and LaneOrchestrator both passed the same JavaScript tests. LaneOrchestrator finished sooner on 9 of 12 projects.

## Quickstart

Use a desktop Codex client with local execution, the Codex CLI with plugin support, Git and Python 3.9–3.14. [Upgrading?](docs/upgrading.md)

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.6.4
codex plugin add laneorchestrator@laneorchestrator
```

**Open a new Codex task** in your project. Choose **Set up** or type `$` to pick LaneOrchestrator Setup. Essential leaves your global profiles and preferences alone.

> `$laneorchestrator-setup Check this installation. Use Essential and leave my profiles and preferences unchanged.`

**Try it on your repo.** Start with a question that leaves your files untouched.

> `$laneorchestrator Review the installation steps in my README without editing files. Tell me which steps you verified.`

For a first feature, try this in an app with a settings page.

> `$laneorchestrator Add notification preferences to settings. Save each user's choices and load them on refresh.`

[See what a good result covers](docs/examples/normal-feature.md), from failed saves to keeping each user’s settings private.

<details>
<summary><strong>Activate the bundled specialists</strong></summary>

> `$laneorchestrator-setup Recommend specialists for this repository. Show the exact files that would change. Wait for approval.`

**Recommended** suggests up to eight profiles. **Custom** lets you pick by name or group. **Complete** activates all 172 bundled specialist agents. No separate Volt download is required.

[Review the preview](docs/onboarding.md) before approving. Profiles apply to projects sharing that Codex home. Start a new task to check which roles loaded.

</details>

<details>
<summary><strong>Install from a local checkout instead</strong></summary>

Use one marketplace source at a time. Review the commit before registering it.

```sh
git clone --branch main https://github.com/KarthikRamesh9149/laneorchestrator.git
cd laneorchestrator
git rev-parse HEAD
python3 -m laneorchestrator version --json
codex plugin marketplace add .
codex plugin add laneorchestrator@laneorchestrator
```

[First task guide](docs/getting-started.md) · [Can't find the skill?](docs/troubleshooting.md#i-cannot-find-set-up-or-either-skill)

</details>

## What it does

**Try the feature from the film** in a project with an API and a TypeScript client.

> `$laneorchestrator Add project pagination and update the typed client. Reuse our existing cursor format and response fields.`

Once the response format is clear, [two specialists can work in parallel](docs/examples/parallel-specialists.md). One updates the API. The other updates the client. Codex then checks they agree on empty pages, invalid cursors and when to stop fetching.

- **[Fixing a typo?](docs/examples/small-change.md)** One agent makes the edit and checks the diff.
- **[Preventing duplicate events after a crash?](docs/examples/high-risk-change.md)** Codex reserves a fresh independent review before editing. If it can't, it stops at diagnosis.

<details>
<summary><strong>Watch the silent preview and see how the decision works</strong></summary>

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/laneorchestrator-product-demo.png">
  <img src="docs/assets/laneorchestrator-product-demo.gif" alt="A recreated Codex task splits project pagination between API and client specialists, then checks their work together." width="100%">
</picture>

<a href="docs/assets/laneorchestrator-product-demo.mp4">Repository MP4</a> · [English captions](docs/assets/laneorchestrator-product-demo.en.srt) · [Earlier walkthrough](docs/assets/laneorchestrator-demo.gif)

LaneOrchestrator uses [routing v3](docs/routing-v3.md) by default. The local planner makes no model call. Unclear scope starts with read-only investigation.

```mermaid
flowchart TD
    A["1 · ASSESS<br/>Assesses scope, complexity, and risk"] --> B{"2 · SELECT<br/>Can the work split safely?"}
    B -->|No| C["One owner"]
    B -->|Yes| D["Specialists with separate files"]
    C --> E["3 · EXECUTE<br/>Reserve any required review before editing"]
    D --> E
    E --> F["4 · VERIFY<br/>Run checks and review the final diff"]
    classDef owner fill:#ccfbf1,stroke:#0d9488,color:#134e4a
    class C,D,F owner
```

</details>

## Measured results

**LaneOrchestrator used fewer tokens on all 12 projects.** Each side started fresh with GPT-6.3 Astra High selected, found its own files and ran its own checks. We tested the first submission independently.

| JavaScript maintenance | Native Codex | LaneOrchestrator |
| --- | ---: | ---: |
| Passed on the first try | 12/12 | **12/12** |
| Reported tokens | 831,272 | **600,650** |
| Shell commands | 59 | **37** |
| Total process time | 437.66 s | **416.58 s** |
| Estimated standard credits | 33.408 | **32.878** |

The installed skill used **230,622 fewer tokens**, **4.82% less time** and **1.59% fewer estimated credits** in total. Most of the token savings came from cached input, which costs less per token. Actual charges and weekly allowance savings remain unknown.

Each task used one agent. Time includes preparation and grading. The film's [two-specialist example](docs/media-production.md) illustrates a different workflow. [Check the 24 runs](https://github.com/KarthikRamesh9149/laneorchestrator/releases/tag/v0.6.4) in the `Direct` rows.

<details>
<summary><strong>Where we saw bigger gains, and where native Codex won</strong></summary>

**When the editor already knows the files.** On 12 different projects, an [optional editor integration](docs/host-adapter.md#send-approved-sources-with-one-worker) used 55.04% fewer reported tokens, 48.65% fewer estimated credits and 21.29% less time than native Astra High. Both got the same approved files and passed 12/12 on the first try.

With permission to adapt settings, the integration used Terra Medium for six isolated edits and Astra High for six coupled changes. Against native Codex with the same settings per task, it used 50.27% fewer tokens.

**When to keep it simple.** On four small parallel Python jobs, both passed all functional checks. LaneOrchestrator used 2.23% more tokens and took 5.44% longer. On [earlier public exercises](reports/v0.6.0/coverage.md), it solved one more task each on HumanEval+ and MBPP+, using more tokens and time on both.

Earlier [Astra-led orchestration](reports/2026-12-17-native-comparison.md) measurements in the [worker data](reports/2026-12-17-native-comparison.csv) exclude the parent conversation.

</details>

## Adaptive model and thinking

**Your model and reasoning level stay put by default.** Tell Codex what matters for this task. Auto balances the work. [Economy, Quality and Fast](docs/operating-modes.md) change the priority without changing your permissions.

| Say | What changes |
| --- | --- |
| “Keep this task economical.” | Limit extra handoffs and reuse context. |
| “Prioritise correctness.” | Add a regression check for behaviour changes. |
| “Finish this quickly.” | Look for work that can safely run in parallel. |

<details>
<summary><strong>Let Codex choose a model, a reasoning level or both</strong></summary>

Ask “Choose the reasoning level only” to keep your model fixed. To unlock both, say “Let LaneOrchestrator choose the model and reasoning level.” All specialists follow the same per-task model and thinking rules.

| Task | Adaptive preference | Reasoning |
| --- | --- | --- |
| Small edit | GPT-6 Luna or GPT-6.1 Terra | High |
| Routine feature | GPT-6.2 Sol or GPT-6.1 Terra | Medium for a feature, High for integration |
| Complex debugging | GPT-6.3 Astra | High or Extra high |
| Independent review | GPT-6.2 Sol or GPT-6.3 Astra | Medium to Extra high, based on risk |

[Host availability](docs/compatibility.md) and [your settings](docs/configuration.md) determine which options Codex can use.

</details>

## Trust, safety, and release evidence

- **Stay in control.** Codex enforces permissions. [Set a task budget](docs/ledger.md) to limit launches and retries and reserve review capacity. A running call can exceed an estimate.
- **Review changes first.** Profile and configuration changes require a preview, a short-lived bound token and approval. [Plugin removal](docs/removal.md) leaves profiles and settings in place.
- **Verify the download.** Check [v0.6.4](docs/releases/v0.6.4.md), the [release assets and evidence](https://github.com/KarthikRamesh9149/laneorchestrator/releases/tag/v0.6.4) and [GitHub artifact attestations](RELEASING.md#verify-a-download).

## FAQ

<details>
<summary>Do I need all 172 specialists?</summary>

No. Essential works without global profiles. Delegation needs permission and a compatible role available in your Codex session.

</details>

<details>
<summary>Can I run it from the command line?</summary>

Yes. Use the installed skill in an arbitrary workspace. From a trusted checkout or resolved plugin root, [`orchestrate --v3`](docs/commands.md) returns a routing decision. Native Windows supports read-only checks. Use WSL for profile changes.

</details>

## Contribute

[Getting started](docs/getting-started.md) · [Contributing](CONTRIBUTING.md) · [Report a bug](https://github.com/KarthikRamesh9149/laneorchestrator/issues/new/choose) · [Share feedback](https://github.com/KarthikRamesh9149/laneorchestrator/discussions) · [Changelog](CHANGELOG.md)

[Privacy](PRIVACY.md) · [Security](SECURITY.md) · [Support](SUPPORT.md) · [Terms](TERMS.md) · [MIT licence](LICENSE) · [VoltAgent credits](NOTICE)

[![CI](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml)
[![Python 3.9–3.14](https://img.shields.io/badge/Python-3.9--3.14-0B6574.svg)](docs/compatibility.md)
[![Runtime dependencies: 0](https://img.shields.io/badge/runtime%20dependencies-0-0B6574.svg)](docs/compatibility.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-0B6574.svg)](LICENSE)
