# Security model

## Assets and inputs

LaneOrchestrator protects repository contents, user configuration, managed profile integrity, routing authority, and external systems reachable through Codex tools. Task text, skill frontmatter, agent descriptions, repository metadata, paths, and capability rankings are untrusted data.

## Invariants

1. The coordination profile is read-only. Direct edits require a writable owner. Consequential work requires a fresh independent review.
2. With [routing v3](routing-v3.md), unknown risk or missing scope evidence requires investigation without edits. The legacy fixed-lane router restricts Luna to bounded low-risk work.
3. Lexical signals supplement the owner's assessment of repository evidence. A v3 assignment inherits the active model and effort unless changes to each field are authorised.
4. Discovery is bounded, source-aware, and does not follow symbolic links. Metadata is an index, never executable instruction text.
5. Installs refuse collisions. Updates and removals require exact recognized managed content; lifecycle operations do not follow caller-controlled symbolic links.
6. All generated profiles omit model and thinking pins. Explicit launch settings must match the active host catalog. Unknown availability is reported as unknown; a profile file does not prove entitlement or execution. Specialist metadata cannot authorize a model override.
7. External, destructive, costly, credential-bearing, or scope-expanding actions remain subject to the host approval boundary.

V3 card digests detect changes. The caller must establish the origin of session facts, capabilities and review evidence. The [local ledger](ledger.md) checks reservations before dispatch. The optional [event adapter](host-adapter.md) relies on a caller-authenticated transport. Neither can enforce a hard in-flight spending ceiling.

## Mutation boundary

Profile and configuration updates use private exact-state previews, bound tokens, matching explicit approvals, descriptor-relative no-follow checks, private temporary files, atomic replacement, and parent-directory synchronization where supported. A changed, expired, or replayed preview fails without publishing a partial configuration document.

The bundled VoltAgent pack is an exact upstream-commit and content-tree pin with its MIT licence retained. Its activation is a separate approval-bound install: it verifies the bundle, rejects symbolic links, collisions, and unrecognized drift. Each file is published atomically, with rollback on handled failures. An interrupted pack upgrade can resume from recognized old/new content; the pack is not a crash-atomic multi-file transaction. Downloading the plugin alone never writes to the host agent directory.

These controls serialize cooperating LaneOrchestrator writers inside the documented POSIX boundary. They do not claim protection from malicious code sharing the same effective user identity, a compromised host, or an external system compromise. Native Windows mutation is disabled in this release; use WSL for configuration and profile mutation.

## Regression boundaries

Security regressions exercise dangling and live destination links, unsafe filesystem objects, bounded metadata reads, high-risk lexical evasions, malformed or replayed plans, and cooperating-writer races. Descriptor-relative POSIX controls protect against other users and unsafe filesystem objects; they do not provide hostile same-effective-user compare-and-swap semantics. Capability metadata remains untrusted index data: it is bounded and ranked as text, never executed as instructions. Diagnostic path and message output is bounded and redacted where it could otherwise expose mutation tokens.

## Static-analysis evidence

The Security workflow uses a bounded standard-library AST scanner for private repositories where GitHub Code Scanning is unavailable. It analyzes the committed `laneorchestrator`, `scripts`, and distributed skill-wrapper trees and saves deterministic SARIF as a workflow artifact. This narrow gate detects a small set of high-confidence Python risks; it is not equivalent to CodeQL. Public repositories run the pinned CodeQL actions and upload Code Scanning results and the analysis database.

## Known limitations

- Lexical risk signals are not complete semantic classification; the trusted router must assess repository evidence.
- Prompt-injection-like metadata cannot override the control plane, but no lexical filter can prove that a model will never follow untrusted text in another host context.
- Deterministic lexical ranking is not an embedding model and does not replace router review.
- Model and custom-agent availability are controlled by the Codex host.
- `CODEX_HOME`, if set, must be absolute. It identifies state and agent roots but does not grant mutation approval.

Report suspected invariant violations through the private process in [SECURITY.md](../SECURITY.md). The fuller [threat model](threat-model.md) records assumptions and non-goals.
