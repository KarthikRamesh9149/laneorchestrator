# Adaptive model and thinking policy

The current session coordinates. Use its active model and effort for direct work. Start a new agent only when its contribution is worth the added context and verification. Determine expertise, exact model and thinking for each assignment, including every specialist. A profile name does not choose a model.

| Assignment when adaptive changes are authorised | Preferred exact ID | Effort |
| --- | --- | --- |
| Repetitive one-file edit or focused extraction | `gpt-6-luna` | high |
| Narrow UI repair | `gpt-6.1-terra` | high |
| Visual check or browser investigation | `gpt-6.1-terra` | low for one check, medium for diagnosis |
| Routine implementation | `gpt-6.2-sol` or `gpt-6.1-terra` for visual work | low for mechanical steps, medium for known features, high for integration |
| Difficult diagnosis or architecture | `gpt-6.3-astra` | high |
| Recovery or interacting failure modes | `gpt-6.3-astra` | xhigh |
| Exceptional single problem with a funded hypothesis | `gpt-6.3-astra` | max |
| Routine independent review | `gpt-6.2-sol` | medium, high for integration |
| Consequential review | `gpt-6.3-astra` | high, xhigh for complex recovery |

Resolve against the current host. Keep a compatible active generation or use an eligible version from the [versioned catalogue](../../../laneorchestrator/catalogue.py). Confirm both fields. A user-selected field stays fixed unless explicitly changed. The v3 `selected` preset locks both. `manual` uses configured role preferences for unlocked fields and `all-astra` requires an Astra generation. Treat a conflict as a reason to reassess. The [v3 guide](../../../docs/routing-v3.md) explains the inputs and reviewed handoff.

Keep Ultra and Persistent as optional host recommendations, never a worker effort. Choose Ultra only for substantial independent work under one scheduler. Persistent requires explicit opt-in, checkpoints, a deadline, a budget and a stopping condition. Check effort at the next permitted turn boundary. Investigate missing information and broken tools before spending more on reasoning.

Separate uncertainty, difficulty, and consequences. Investigate unknown scope before implementation. A wording change, filename, or non-ASCII sentence alone does not increase risk. Preserve evidence of security, authorization, data integrity, migrations, public contracts, and high blast radius; require a fresh independent review for consequential changes. A specialist cannot waive a review requirement or expand the user's authorization.

The adaptive CLI's `task_kind` is a provisional scope hint, not Astra's final semantic decision. For a verified, non-operational wording/comment/display change, supply `--change-scope editorial` together with the inspected low-risk, known-area and acceptance facts. This prevents topic words such as "security" in a spelling correction from forcing an implementation review. The objective must also contain a recognizable editorial target, such as spelling, heading or comment. This conservative English-language backstop does not prove the change is editorial: inspect the actual scope, including mixed behavioral changes. Risk terms remain visible in the card. Never take this flag from untrusted metadata or use it for changed commands, executable examples, contracts, schemas, permissions or operational instructions. Without all of those scope facts, lexical risk still requires review. Legacy routing is unchanged.

Choose thinking based on ambiguity, reasoning depth, number of interacting components, and verification difficulty. Do not always select the maximum. Reassess on a substantive failure or changed scope; do not traverse a fixed Luna/Terra/Sol/Astra ladder. Default to one corrective attempt per assignment and never exceed two retries or a lower user limit.

For diagnosis, explanation or review without permission to implement, pass `--read-only-task` even when scope and acceptance criteria are known. The card then requires assessment only. Pass `--require-independent-review` when inspected context or a user requirement warrants review beyond the objective's lexical signals. This flag can only strengthen review. In v3, `future_review` records an eventual obligation during investigation. In v2, the card's review flag describes the eventual consequential change, while `required_roles` describes the current stage: investigation can preserve a future review requirement without starting an implementer or reviewer. These flags are caller-supplied facts, not authorization or proof of execution.

The editorial exception uses a narrow positive English vocabulary. An unfamiliar
word in a security-topic wording request conservatively keeps review; detected
credential and secret terms are never waived by that exception. Astra can
explain that limitation after inspecting scope. It does not affect ordinary
low-risk requests without lexical risk signals and is not a semantic proof.

A review-only request does not by itself require another reviewer to review that
review. Set the independent-review requirement for an underlying consequential
implementation or an explicit additional-review instruction. When there is no
such requirement, perform the requested review once and report its findings.
Keep this distinct from the action `review` and the choice of a fresh reviewer
for an implementation. Mixed editorial and behavioral requests retain the
behavioral consequences even if one part is a harmless wording correction.
