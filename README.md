# LaneOrchestrator

> **Astra-led orchestration for Codex with 172 bundled specialist agents.**

[![CI](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/KarthikRamesh9149/laneorchestrator/actions/workflows/ci.yml)
[![Python 3.9–3.14](https://img.shields.io/badge/Python-3.9--3.14-blue.svg)](docs/compatibility.md)
[![Runtime dependencies: 0](https://img.shields.io/badge/runtime%20dependencies-0-blue.svg)](docs/compatibility.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

LaneOrchestrator helps Codex decide when to work directly, when to bring in a specialist and how to verify the result within your budget. A typo stays with the current agent. A feature can split across two owners. A payment fix needs an independent review before handoff.

**[LaneOrchestrator v0.4.0](docs/releases/v0.4.0.md) uses [routing v3](docs/routing-v3.md) by default.** Start with `$laneorchestrator`. Describe the task in plain language. Workers and reviewers inherit your current model and thinking level unless you allow changes to each setting. The demo below shows the earlier `v0.3.0` workflow.

<p align="center">
  <a href="docs/assets/laneorchestrator-product-demo.mp4">
    <img src="docs/assets/laneorchestrator-product-demo.gif" alt="LaneOrchestrator product tour: Astra chooses specialist expertise, model and thinking, followed by verification and independent review" width="840">
  </a>
</p>

<p align="center"><strong>78-second v0.3.0 product demo:</strong> three automatic routing examples: Astra handles complex recovery logic, Astra coordinates and reviews Sol’s implementation, and Astra delegates to Terra specialists in the CLI. The GIF is a short preview; the MP4 contains the complete demo. <a href="docs/assets/laneorchestrator-product-demo.mp4">Watch the full-resolution MP4.</a></p>

```mermaid
flowchart TB
    TASK["YOUR TASK<br/>Prompt + repository context"] --> ROUTER{"CURRENT COORDINATOR<br/>Assesses scope, complexity, and risk<br/>Chooses expertise + model + thinking"}
    ROUTER -->|"Simple or tightly coupled"| DIRECT["CURRENT AGENT<br/>Keep the selected settings"]
    ROUTER -->|"Separate ownership helps"| MATCH["172 SPECIALISTS<br/>Choose expertise and check the loaded profile"]
    MATCH -->|"Default"| INHERIT["INHERIT SESSION SETTINGS<br/>Keep the active model and thinking"]
    MATCH -->|"Changes authorised"| ADAPT["ADAPT EACH UNLOCKED SETTING<br/>Check host support for the assignment"]
    INHERIT --> RESERVE["RESERVE CAPACITY AS NEEDED<br/>Keep room for required checks and review"]
    ADAPT --> RESERVE
    DIRECT --> RESERVE
    RESERVE --> VERIFY["IMPLEMENT AND VERIFY<br/>Relevant checks + evidence<br/>Fresh review for consequential changes"]
    VERIFY --> DONE["COMPLETED WORK<br/>Changes + verification + remaining limitations"]
    classDef task fill:#0F172A,stroke:#334155,color:#F8FAFC,stroke-width:2px;
    classDef router fill:#4F46E5,stroke:#818CF8,color:#FFFFFF,stroke-width:3px;
    classDef routine fill:#CCFBF1,stroke:#0D9488,color:#134E4A,stroke-width:2px;
    classDef astra fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95,stroke-width:2px;
    classDef done fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:3px;
    class TASK task;
    class ROUTER router;
    class MATCH,INHERIT,ADAPT routine;
    class RESERVE,VERIFY astra;
    class DONE done;
```

> Explicit user settings take priority. A suggested model becomes execution evidence only when the host confirms it.

## What ships in the box

| Layer | Included | Why it matters |
| --- | --- | --- |
| **Control plane** | The current coordinator, two executor roles and an independent reviewer | Each assignment gets its own decision and verification criteria. |
| **Specialist pack** | **172 MIT-licensed VoltAgent profiles**, bundled in this plugin | Codex can draw on focused expertise without the user finding and wiring every profile themselves. |
| **Safety boundary** | Read-only routing, bounded discovery, previews, bound tokens, and explicit approval | A specialist cannot expand the authorised scope or waive review. |
| **Portable interface** | `$laneorchestrator` for Codex and a standard-library JSON CLI | Useful in everyday chat-driven work and repeatable automation. |

With your session locked to GPT-6.3 Astra Medium, a frontend specialist keeps those settings for both investigation and implementation. If you allow both settings to change, the same specialist could use GPT-6.1 Terra Medium for a visual investigation and GPT-6.2 Sol High for integration.

## Start here

Use a reviewed checkout containing the v0.4.0 skill. For an existing installation, follow [release channels and upgrades](docs/upgrading.md).

You need Git, Python 3.9–3.14, a Codex client with plugin support, and access to the models selected by your host. Run setup on macOS, Linux, or WSL. If you already have the checkout, start at `codex plugin marketplace add .` from its root. For a new checkout, clone `main` and check the version before installation.

```sh
git clone --branch main https://github.com/KarthikRamesh9149/laneorchestrator.git
cd laneorchestrator
python3 -m laneorchestrator version --json
codex plugin marketplace add .
codex plugin add laneorchestrator@laneorchestrator
python3 -m laneorchestrator setup
```

Review the proposed profile files and confirm once. Setup activates the four control profiles and 172 specialists. **No separate Volt download is required.** Open a new Codex task in the repository you want to change so the host can load the new profiles. Then describe the work:

> `$laneorchestrator Add notification preferences to settings. Save per user and restore them after reload.`

The current agent inspects the code and decides whether a specialist would help. It reserves capacity for any required review before editing and reports the checks it ran.

**Success looks like:** setup finishes without unresolved readiness failures; a new Codex task can use the skill and loaded profiles; its handoff names the changes and the checks actually run. See the [complete first-task guide](docs/getting-started.md) for readiness checks and [troubleshooting](docs/troubleshooting.md) if a step fails.

<details>
<summary>Install the historical v0.3.0 workflow instead</summary>

LaneOrchestrator v0.3.0 includes the Astra workflow shown in the demo and uses schema 2. Check the [release assets and evidence](https://github.com/KarthikRamesh9149/laneorchestrator/releases) before installing this pinned version.

```sh
codex plugin marketplace add KarthikRamesh9149/laneorchestrator --ref v0.3.0
codex plugin add laneorchestrator@laneorchestrator
```

</details>

<details>
<summary>Activate the bundled specialists separately</summary>

For partial installation or automation, use the [advanced profile lifecycle](docs/commands.md#mutating-commands). The [migration guide](docs/upgrading.md) covers old profiles with fixed model settings. Installation and migration are separate from authorizing normal work in your project.

</details>

![LaneOrchestrator walkthrough: automatic selection, implementation and review](docs/assets/laneorchestrator-demo.gif)

## What it does and how the agents work together

```mermaid
flowchart LR
    ASSESS["1 · ASSESS<br/>Inspect the task<br/>Resolve unknown scope"] --> SELECT["2 · SELECT<br/>Expertise + model + thinking<br/>Supported by this host"]
    SELECT --> EXECUTE["3 · EXECUTE<br/>Explicit launch settings<br/>Bounded task ownership"]
    EXECUTE --> VERIFY["4 · VERIFY<br/>Proportionate checks<br/>Independent review when required"]
    classDef classify fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95,stroke-width:2px;
    classDef match fill:#CCFBF1,stroke:#0D9488,color:#134E4A,stroke-width:2px;
    classDef execute fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E,stroke-width:2px;
    classDef verify fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px;
    class ASSESS classify;
    class SELECT match;
    class EXECUTE execute;
    class VERIFY verify;
```

1. **Inspect first.** The current agent checks the repository, risk and acceptance criteria. It handles straightforward work directly.
2. **Choose expertise and execution settings.** All 172 specialists support per-task model and thinking choices. Catalog descriptions cannot grant permissions or waive review.
3. **Reserve before launch.** Hold capacity for required checks before editing. Reserve each new assignment separately. Codex receives an exact model and reasoning effort.
4. **Verify before handoff.** Check the changed behavior proportionately. Consequential changes receive a fresh independent review, including when Astra wrote the implementation.

A `security-auditor` can contribute security expertise while keeping your chosen model and thinking. Its metadata cannot reclassify a consequential change as low risk or authorize an external action. The host’s permissions and the user’s scope continue to apply.

## 172 specialists, organized for real work

The bundle is a pinned snapshot of the [VoltAgent Awesome Codex Subagents collection](https://github.com/VoltAgent/awesome-codex-subagents), preserved with its MIT licence and installed under LaneOrchestrator-owned names. It covers far more than generic “coding agents.”

| Work area | Example bundled specialists | Typical use |
| --- | --- | --- |
| **Architecture and delivery** | `architect-reviewer`, `code-mapper`, `project-manager`, `refactoring-specialist` | Map a change, choose boundaries, and keep a refactor controlled. |
| **Application engineering** | `backend-developer`, `frontend-developer`, `fullstack-developer`, `api-designer` | Implement a feature with the right application-level context. |
| **Platforms and languages** | `fastapi-developer`, `django-developer`, `nextjs-developer`, `golang-pro`, `rust-engineer`, `dotnet-core-expert` | Work with framework and language-specific conventions. |
| **Data and AI** | `data-engineer`, `data-scientist`, `machine-learning-engineer`, `llm-architect`, `eval-engineer` | Build data flows, model-backed features, and evaluation paths. |
| **Cloud and operations** | `cloud-architect`, `devops-engineer`, `kubernetes-specialist`, `sre-engineer`, `terraform-engineer` | Design, ship, and operate infrastructure changes. |
| **Security and trust** | `security-auditor`, `penetration-tester`, `compliance-auditor`, `gdpr-ccpa-compliance`, `model-risk-manager` | Add focused analysis inside the mandatory high-risk lane. |
| **Product and quality** | `product-manager`, `ui-designer`, `accessibility-tester`, `qa-expert`, `test-automator` | Turn product intent into an accessible, testable outcome. |

Every generated managed profile omits fixed model and thinking settings. The raw upstream source and MIT attribution remain intact. See [how host bindings work](docs/host-adapter.md).

## See it in practice

| You ask | LaneOrchestrator does | Specialists that may help |
| --- | --- | --- |
| “Fix this README typo.” | The current agent fixes the typo and checks the diff. | No additional agent. |
| “Add filtering to our FastAPI reporting endpoint.” | The owner checks the API contract, invalid filters and empty results. | `fastapi-developer`, `api-designer`, `test-automator`. |
| “Track down this intermittent state-management bug.” | The owner investigates without edits until the scope is clear. | `react-specialist`, `debugger`. |
| “Change OAuth token storage and update the public API.” | The owner reserves a fresh independent review before work begins. | `security-auditor`, `api-designer`, `penetration-tester`. |

These examples illustrate possible decisions. A model or specialist name alone says nothing about a completed run.

## Adaptive model and thinking

Routing v3 checks the active host before each assignment. These are starting preferences when the user permits model and effort changes.

| Task | Model choice | Thinking |
| --- | --- | --- |
| Direct work | Current session | Keep the active effort |
| Small, isolated edits | GPT-6 Luna or GPT-6.1 Terra | High |
| Browser and visual investigation | GPT-6.1 Terra | Low for one check, Medium for diagnosis |
| Routine implementation | GPT-6.2 Sol or GPT-6.1 Terra | Low for mechanical steps, Medium for a feature, High for integration |
| Cross-service diagnosis or recovery | GPT-6.3 Astra | High or Extra high |
| Independent review | GPT-6.2 Sol or GPT-6.3 Astra | Medium for routine checks, High or Extra high for consequential changes |

The original preset names these families Luna or Terra for bounded edits and Sol or Terra for routine work. Examples such as Sol/high, Terra/medium, Sol/medium resolve to exact host IDs in the [v3 guide](docs/routing-v3.md). Any of the 172 specialists can use a supported pair for an authorised assignment.

Choose `selected` to lock both settings even when adaptation is allowed, `all-astra` to stay within the Astra family, or `manual` for explicit preferences. Review [configuration](docs/configuration.md) before changing a preset.

The skill calls `orchestrate --v3` internally. Existing prompts with `$laneorchestrator --v3` still work. For CLI integrations, unversioned `orchestrate` retains schema 2. The legacy `route` and `orchestrate --legacy` commands retain the fixed-lane contract.

## Built to stay in your control

- **Standalone by default.** The four control profiles are enough to route work; activating specialists is optional.
- **No automatic global installation.** The 172 profiles are bundled with the plugin, but activation is an explicit, reviewable mutation.
- **No silent model substitution.** Unsupported settings require reassessment. Requested, accepted, and runtime-observed settings are separate evidence.
- **Untrusted metadata stays untrusted.** Discovery is bounded, source-aware, and no-follow; prompt-injection text in metadata cannot change the control plane.
- **Every mutation has evidence.** Profile and configuration changes use a preview, a short-lived bound token, and a matching approval value.
- **Budget checks in v3.** The [local ledger](docs/ledger.md) defaults to eight controlled launches, two concurrent children and one retry per assignment. It reserves review capacity and blocks new calls when capped usage is unknown. In-flight limits depend on the host.

For direct integration or source development, use `python3 -m laneorchestrator` only from a source checkout or a resolved installed plugin root. In an arbitrary workspace, use the skill.

## Trust, safety, and release evidence

- The [v0.3.0 release](https://github.com/KarthikRamesh9149/laneorchestrator/releases/tag/v0.3.0) pins the earlier Astra workflow. The v0.4.0 instructions here describe the source checkout.
- Release verification covers the protected tag workflow, exact archives, generated `SHA256SUMS`, attestation, and public installation. Source version strings alone do not establish those results.
- The tag-triggered [release workflow](.github/workflows/release.yml) validates the repository, verifies generated assets, and emits GitHub artifact attestations.
- Read the [security model](docs/security-model.md) and [threat model](docs/threat-model.md) for boundaries and known limitations.
- Use the [security policy](SECURITY.md) to report a vulnerability privately; do not put sensitive reproduction details in an issue.

Security evidence is layered and bounded. It supports careful use and review; it is not a promise that every environment or future change is risk-free.

## FAQ

### Do I need Volt or another agent-pack download?

No. LaneOrchestrator includes the 172-profile VoltAgent specialist pack in the plugin. The pack becomes available to Codex after the separate preview-and-approval activation above; the core routing profiles work even when you never activate it.

### Are the 172 agents downloaded with the skill?

Yes. They are included in the plugin and verified as a pinned upstream source tree. Activation is separate because it writes custom-agent files into the Codex home directory. That separation prevents a plugin installation from silently changing a user’s global agent setup.

### Can any specialist use Astra or another model?

Yes. All 172 generated specialists support per-task model and thinking selection. The current coordinator chooses from host-supported options within your constraints. Expertise never grants permission to broaden scope or bypass independent review.

### Does it ask again before every edit?

No. The skill continues normal repository work the user has already authorized. Profile installation and configuration lifecycle changes have their own exact preview-and-approval flow. Host permissions still apply.

### What if a model or profile is unavailable?

The current owner reassesses the affected task and reports the limitation. It can keep eligible work direct. If mandatory review is unavailable, implementation stops. When model or thinking observations are unavailable, execution evidence says unknown.

### Does it work on Windows?

Read-only control-plane commands are supported on native Windows. Use WSL for profile or configuration mutation; see [compatibility](docs/compatibility.md) for the exact boundary.

### How do I update or remove it?

Follow [release channels, migration and removal](docs/upgrading.md). Updating a plugin and updating the host-loaded agent profiles are separate steps. Plugin removal does not remove managed profiles or configuration.

## Learn more and contribute

- Try the [v3 routing walkthrough](docs/routing-v3.md) and [native Codex comparison protocol](docs/workflow-benchmark.md).
- Inspect [live GPT-6.3 Astra comparisons](reports/2026-12-17-native-comparison.md) across package edits, specialist workers and two public Python task sets. The report includes failed attempts and the limits of usage estimates.

- Browse the [documentation index](docs/README.md) for guides by task.
- Start with [getting started](docs/getting-started.md), then see the [command reference](docs/commands.md), [concepts](docs/concepts.md), and [specialist catalog](docs/commands.md#read-only-commands).
- Explore [small](docs/examples/small-change.md), [normal](docs/examples/normal-feature.md), and [high-risk](docs/examples/high-risk-change.md) route examples.
- See [live execution evidence](docs/live-validation.md) and [launch media production](docs/media-production.md) for reproducibility and limitations.
- Use the [feedback guide](docs/user-feedback.md) for an opt-in trial that keeps outcomes, corrections, and unknown usage separate.
- Review [configuration and recovery](docs/configuration.md), [troubleshooting](docs/troubleshooting.md), [architecture](docs/architecture.md), and [benchmarks](docs/benchmarks.md).
- Contributions should preserve the control-plane boundary and leave fresh verification evidence. Run `sh scripts/validate.sh` before opening a pull request; [CONTRIBUTING.md](CONTRIBUTING.md) explains the contribution, evidence, and rollback expectations.

Licensed under the [MIT License](LICENSE). [NOTICE](NOTICE) records clean-room and bundled-pack provenance.
