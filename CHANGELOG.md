# Changelog

All notable changes are documented here. The project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.6.4] - 2026-12-18

- Keep the CLI health check reliable when another process creates a sibling directory. Check the executable and its parent chain again before launch.
- Explain how to select the installed skills and keep read-only review instructions focused on inspection.
- Keep a one-file Economy edit with a prepared owner when an optional worker would use the same settings. Preserve requested handoffs, checks and review holds.
- Refuse a reviewer from a reused thread when host receipts show a conflict. Reconcile a confirmed in-flight turn after a disconnect.
- Track coordinator usage from the first reservation on supported hosts. Missing totals and incomplete review stay visible.
- Bundle an [opt-in source handoff](docs/host-adapter.md#keep-one-approved-file-with-the-current-owner). Integrations must bind approval to the exact request, workspace, source and provider.
- Add [256 sanitised attempts](reports/v0.6.3/README.md) from the prior version and offline checks for their reported results.

## [0.6.3] - 2026-12-18

- Keep the two planning starters read-only when a host provides write access and proposed workers. Verify both from the extracted package.
- Distinguish a description of a `plan()` function from a separate request to plan before editing.
- Add `usage status --task ID --brief` for a compact view of task limits, free slots, holds and missing measurements. A refused policy supplies no usable balance.
- Keep measured overruns visible when final counters are incomplete. Preserve the full status format.
- Validate source ZIP entry counts against the size of the central directory. The separate desktop ZIP retains its existing limits.
- Add [110 sanitised attempts](reports/v0.6.2/README.md) and offline checks for the earlier comparisons.

## [0.6.2] - 2026-12-17

- Keep explicit planning and deferred edits read-only, even when a caller supplies a known scope, acceptance criteria and a writable worker.
- Keep planning lightweight by checking the relevant sources alongside the routing decision. Include successful and failing scenarios in the proposed checks.
- Identify conflicting options in a brief routing request without printing file names or task details.
- Show the [cost of an uncached request](docs/ledger.md#estimate-before-dispatch) alongside the estimate based on reported usage. Missing cache counts stay unknown.
- See the [patch notes and evidence](docs/releases/v0.6.2.md) for upgrade and verification steps.

## [0.6.1] - 2026-12-17

- Combine Essential setup checks in one read-only command without scanning the project.
- Guide editor workers away from shell-reserved names and unchecked patch counts.
- Keep the actual objective, constraints and observed risks intact when handing a task to the router. Preserve the block on retries that change the facts.
- Show how a trusted editor or CI client can [pass approved sources to one worker](docs/host-adapter.md#send-approved-sources-with-one-worker). This example ships with the source archive only.
- Explain [when to use the example](docs/releases/v0.6.1.md) and the checks the host still needs to perform.
- Compare 28 maintenance projects across five workflows and test the optional editor policy on 12 more. [Replay the results](docs/releases/v0.6.1.md#what-do-the-comparisons-show) with the raw counters and paired intervals.

## [0.6.0] - 2026-12-17

- Combine a direct routing check with a [focused source read](docs/routing-v3.md#read-source-during-a-decision). Keep deferred no-edit requests read-only and avoid asking workers to repeat the assessment.
- Publish [paired results](reports/v0.6.0/README.md) with offline checks for shared controls, missing counters, required reviews and corrections.
- Add the [setup skill](docs/onboarding.md). Essential leaves global profiles and preferences unchanged. Recommended, Custom and Complete offer reviewed activation of up to 172 specialists.
- Add [Auto, Economy, Quality and Fast](docs/operating-modes.md) for individual tasks. Keep the model and reasoning effort locked independently unless the user permits a change and the host supports it.
- Expand [task accounting](docs/ledger.md) with measured and estimated usage, coverage, retries, elapsed time and settings mismatches. Preserve review capacity and spending across corrections.
- Limit each specialist to its assigned work and remove the MCP server declarations from the generated browser debugger and documentation researcher profiles. Support [reviewed updates](docs/upgrading.md) of exact earlier pinned and model-neutral profiles. Leave customised files intact.
- Add a separately verified, skills-only desktop plugin ZIP, light and dark artwork, a [silent walkthrough](docs/media-production.md), [privacy information](PRIVACY.md) and [removal instructions](docs/removal.md).
- Document the [v0.6.0 evaluation](docs/evaluation-0.6.0.md), including what the checks establish and where host evidence is still needed.

## [0.5.0] - 2026-12-17

- Route once and hand each reserved specialist a focused brief with its allowed files, checks and review requirements.
- Add `--brief` for single-owner decisions and `--focus` for bounded source excerpts supplied on standard input. Keep excerpts out of the routing decision.
- Group related reads and verification steps. Preserve full checks when scope, risk or failures require them.
- Preserve independent review for stream and checkpoint recovery. Distinguish restoring a number's sign after rounding from restoring files or snapshots.
- Measure reported tokens and elapsed time per verified completion. Include [78 matched comparisons](reports/2026-12-17-native-comparison.md), with unsuccessful attempts and corrections.
- Check plugin manifests against the package version independently of the unchanged v0.4.0 profile templates.

## [0.4.0] - 2026-12-15

- Make routing v3 the default for `$laneorchestrator` and implicit skill use. Keep unversioned CLI calls on schema 2 and preserve the `--legacy` contract.
- Choose direct work, bounded specialist assignments, isolated parallel edits or fresh review. Validate exact model and thinking pairs against the active host. Inherit each setting unless a change is authorised.
- Reserve task capacity with a local SQLite ledger, reconcile launch events and assess evidence against the verified change. The optional App Server adapter uses a host-supplied connection.
- Support reviewed upgrades of exact v0.3.0 core profiles and preserve backups before replacement.
- Add a six-pair offline evaluation protocol. Keep historical results separate from new trials.
- Separate experiment completion, external-test results and review acceptance in
  workflow reporting; expose coordination and shared-review overhead separately.
- Add offline pilot summaries and a selectable fixed-Astra baseline for future
  runs while preserving a resumed experiment's original settings.
- Reduce repeated coordination and inspection in dispatch guidance, and require
  explicit acceptance contracts where ambiguity affects verification.
- Record the five-call budget-stopped pilot with retained failures and the
  observed host discovery limitation; no efficiency advantage is claimed.

## [0.3.0] - 2026-09-09

- Add an opt-in, bounded adaptive-versus-fixed executable workflow comparison,
  with external verification, independent review and explicit usage evidence.
- Support exact adoption of initial legacy profiles and migration from receipted
  v0.2.4 installations; retain drift refusal and backup/uninstall checks.
- Add host-ledger usage checks with per-agent counters, call and retry limits,
  unknown-usage handling, and explicit limits on token-budget enforcement.
- Preserve independent review for mixed editorial/security clauses and clarify
  that a review-only request does not automatically require recursive review.

- Rebuild the Astra source quickstart, task-oriented documentation index, adaptive examples, migration recipes and contributor/support guidance. Keep the old fixed-lane examples explicitly isolated as compatibility references.

### Added

- A frozen 200-task and 100-extreme-case adaptive contract corpus, offline evaluator and bounded opt-in live decision sample. Contract scores do not claim end-to-end model accuracy.

- Astra-led task assessment and host-validated model/thinking selection, with adaptive, all-Astra and manual presets.
- Per-task model and thinking support for all four core profiles and 172 bundled specialists.
- Exact legacy specialist upgrades, recognized partial-state recovery and reviewed uninstall.
- Opt-in live implementation smoke checks and separate fixture review, with sanitized evidence and explicit runtime-observation limits.
- One 65-second Astra film combining Codex desktop and CLI demo recreations, a README GIF preview, and reproducible media production tools.

### Changed

- Adaptive cards accept an explicit host-inspected editorial scope, preserving risk evidence while avoiding unnecessary review for verified non-operational wording changes.
- Read-only task intent prevents implementation stages even when the repository is understood; explicit context-based review requirements are preserved without changing the task's complexity classification.

- Routine implementation uses Sol or Terra with thinking chosen by Astra; small scoped work uses Luna/high or Terra/high. Demanding work can use Astra.
- Default orchestration returns schema-2 assessment evidence awaiting an Astra decision. Legacy `route` and `orchestrate --legacy` preserve the prior fixed-lane contract.
- Schema-1 configurations remain readable; reviewed writes use schema 2. Model preferences no longer require profile regeneration after migration.
- Setup and lifecycle previews expose complete proposed content and exact destinations.
- The bounded Luna executor can write within its workspace.

### Security

- Adaptive risk detection normalizes compatibility-width text, invisible format characters and common Cyrillic lookalikes. Incomplete role evidence now returns a validation error instead of a lookup failure. Legacy routing behavior is preserved.

- Consequential implementations require a separate independent review, including Astra implementations.
- Preserve bounded metadata discovery, upstream content pins, explicit lifecycle approval, exact-state checks and user-edit refusal.
- Unsupported host model/thinking combinations are rejected without silent substitution. Disk profile readiness remains separate from host-loaded availability and execution evidence.

## [0.2.4] - 2026-08-13

### Fixed

- Correct the public compatibility statement to distinguish the verified `v0.2.3` CI matrix from evidence required for later revisions.
- Document the pinned marketplace update and removal path, including the separate previewed lifecycle for managed profiles and configuration.

### Security

- Apply the audit's bounded release, metadata, routing, and installer hardening before publication; see the `v0.2.4` release notes for the user-facing boundaries.

## [0.2.3] - 2026-08-13

### Added

- Add the interactive `python3 -m laneorchestrator setup` first-run flow for one reviewed installation of four control profiles and 172 bundled specialists (176 profiles total).
- Add TTY-bound confirmation, combined preview fingerprints, read-only `setup --json` readiness output, resumable core-first recovery, and native-Windows WSL guidance.
- Keep the explicit `profiles` and `voltagent` preview/apply commands available as the advanced automation path.

### Safety

- Require both terminal input and output; piped, redirected, empty, interrupted, or unrecognized confirmations never apply a setup plan.
- Verify the final control-profile doctor checks and specialist-pack status after setup; refuse drift, collisions, partial packs, and unsafe filesystem state.

## [0.2.2] - 2026-08-11

### Added

- Bundle the pinned, MIT-licensed VoltAgent Codex specialist pack (172 profiles) with exact content verification and attribution.
- Add reviewed `voltagent` inventory, status, preview, and approval-bound installation commands.

### Security

- Refuse unsafe plan state, symbolic links, partial installs, profile drift, and collisions before specialist-pack publication.
- Keep the bundled specialists namespaced and Terra/High so they cannot change LaneOrchestrator's Luna/Terra/Sol routing authority.

## [0.2.1] - 2026-08-11

### Security

- Remove local root, directory, and file paths from discovery warnings before they reach JSON output.
- Preserve credential-detection regression coverage without storing a secret-named synthetic value that creates misleading CodeQL evidence.

### Changed

- Advance the protected public installation reference and managed-profile template identity to `v0.2.1`.

## [0.2.0] - 2026-08-11

### Added

- Multi-platform CI across Python 3.9 and current Python.
- Auditable routing facts and normalized high-risk signal detection.
- Verified project-context signals and matched-term evidence in capability ranking.
- Bounded, no-follow discovery for both skill and agent metadata.
- Contributor, security, support, architecture, and threat-model documentation.
- Progressive setup, configuration, compatibility, command, recovery, and benchmark documentation.
- Deterministic route examples, terminal demonstration source, Mermaid architecture source, and self-contained social preview asset.
- Public bug and feature forms with private security-report routing.
- Isolated lifecycle journeys and direct regression replays for routing, discovery, plans, and managed profiles.
- An exactly 100-case deterministic acceptance suite spanning routing, discovery, approvals, fallbacks, installers, archives, malformed inputs, and standalone skill entry points.

### Changed

- Extracted the agent installer into a testable Python module behind the existing shell command.
- Strengthened malformed-input validation and capability deduplication.
- Upgraded CI actions to current Node.js 24 releases pinned by immutable commit SHA.
- Documented the canonical module CLI while retaining legacy helper wrappers through 0.2.0.
- Bounded metadata readers now reject non-regular files before reading them.
- Hardened approval binding, Luna containment, release verification, benchmark integrity, duplicate-key handling, AST/JSON bounds, and trusted capability provenance after the canonical security review.

## 0.1.0 - 2026-08-07

### Added

- Initial LaneOrchestrator plugin with Luna, Terra, and Sol routing lanes.
- Local skill and custom-agent discovery.
- Collision-safe custom-agent installer.
- Routing matrix, end-to-end coverage, and security hardening.
