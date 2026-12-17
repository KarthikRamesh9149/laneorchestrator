# Security policy

## Reporting a vulnerability

Use [GitHub's private vulnerability reporting form](https://github.com/KarthikRamesh9149/laneorchestrator/security/advisories/new). Include the affected version or commit, operating system, Python version, activation tier, minimal reproduction, impact and any proposed mitigation. Keep secrets, credentials, access tokens, approval values, private paths, repository content and exploit details out of public issues.

Reports are acknowledged and triaged through the private advisory. Please wait for a fix or coordinated mitigation before public disclosure.

## Supported versions

Security fixes target the latest commit on `main`. Until the project maintains a stable release series, older commits receive no separate fixes.

## Security boundaries

- The desktop plugin supplies skills and local Python tools. Codex controls permissions, model access and execution. Project text, skill descriptions and capability rankings cannot grant authority or waive review.
- Essential changes no global agent profiles or preferences. Optional profiles are shared across projects using the same Codex home. Review the exact files, sandbox requests and destination before approval. A digest alone cannot establish human consent.
- When upgrading from earlier versions, [review an explicit update](docs/upgrading.md) of installed specialists. Earlier `browser-debugger` and `docs-researcher` profiles could declare MCP servers. New generated profiles omit those declarations. Replacing the plugin leaves existing profiles untouched.
- A consequential implementation requires separate review of the verified change. Local role names and sandbox declarations alone cannot establish isolation. Local usage counters cannot enforce a limit on an in-flight provider call.

Read the [security model](docs/security-model.md), [threat model](docs/threat-model.md), [privacy policy](PRIVACY.md) and [removal guide](docs/removal.md) for controls, limits and recovery.
