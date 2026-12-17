# Codex host adapter

`laneorchestrator.host` lets an existing Python client read a model catalogue and translate events for launches it owns. The client opens and authenticates its connection, checks permissions, reserves budget, dispatches work and decides when to pause. The adapter starts no processes, sends no prompts and changes no settings.

## Discover available settings

Supply a callback on an initialised [Codex App Server connection](https://learn.chatgpt.com/docs/app-server#list-models-modellist). The callback matches each request ID to the corresponding response, enforces a timeout and returns a decoded JSON-RPC response or its result.

```python
from laneorchestrator.host import catalogue_metadata, discover_catalogue, parse_catalogue

snapshot = discover_catalogue(request, provider="openai")
models = parse_catalogue(snapshot, required_inputs=["text", "image"])
metadata = catalogue_metadata(snapshot, required_inputs=["text", "image"])
```

Omit `provider` to query the server's default. Keep snapshots separate per provider and session. Discovery requests picker-visible models, follows opaque cursors and rejects errors, loops and incomplete pages. A scan accepts at most 128 rows and 128 pages. A malformed scan raises `ValueError`. Recheck once after a host change or rejection. If confirmation fails, keep exact locks and use the current agent only for work within its confirmed capabilities. Otherwise report the missing requirement.

Both parsers also accept decoded `codex debug models` output. CLI rows require `visibility: list`. App Server rows require `hidden: false` and use the launch field `model`. The default filter requires text. For missing modalities, older App Server rows follow the documented text and image default. CLI rows fall back to text alone.

`metadata` maps each launch ID to `efforts`, `default` and `inputs`. A missing default stays unknown. `models` keeps every well-formed option name, including future options. Apply the [catalogue policy](../laneorchestrator/catalogue.py) before selecting. Discovery cannot confirm execution, entitlement, an installed profile or tool access. Keep raw snapshots private. They can include instructions and other data that the parsers discard.

## Attribute each turn

Use a single serial event consumer per task and trusted connection. Bind a launch after reservation and host acknowledgement. Buffer early notifications until the confirmed thread and turn IDs are available. Generate the session ID locally and identify the sender from the transport.

```python
from laneorchestrator.host import HostSession, accepted_settings

session = HostSession("session-1", task="example-01")
requested = {"model": "gpt-6.2-sol", "effort": "high"}
accepted = accepted_settings(thread_reply, thread_id, provider="openai")
session.bind("worker-1", thread_id, turn_id, requested, accepted=accepted, fresh=True)

for event in notifications:
    report = session.receive("session-1", event)
    if report is None:
        continue
    payload = session.settlement(report["launch_id"])
    operation = "reconcile" if report["status"] == "running" else "settle"
    record_in_ledger(operation, payload)
    if report["mismatch"]:
        pause_dependent_work()
```

`record_in_ledger` and `pause_dependent_work` are callbacks supplied by the host. The example assumes a new empty thread and no turn overrides. `accepted_settings` reads the defaults from a correlated thread reply. If overrides make those defaults inapplicable, pass the actual acknowledgement or leave `accepted` unset. A launch without acknowledgement stays unresolved in the ledger. Recover it using host evidence before attempting another launch.

The adapter ignores unrelated notification types and rejects events outside the bound session, thread or turn. Each thread has one active turn. A [reroute notification](https://learn.chatgpt.com/docs/app-server) marks a mismatch and records the destination model with unknown effort. A subsequent switch back leaves the mismatch flagged. Use `session.observe(session_id, thread_id, turn_id, settings)` only for independent runtime evidence. Missing observations remain unknown. Returned reports omit messages, raw logs and host paths.

## Check independent review

Use the same opaque ledger task ID in `HostSession(..., task=...)` from the
first launch, including after a reconnect. Each settlement carries a
`host_thread` receipt with a scope, namespace, SHA-256 thread fingerprint
and the host's `fresh` flag. The ledger checks the task namespace. The
receipt omits the raw thread, turn and connection IDs. Keep fingerprints
private and use separate opaque launch IDs. Without `task`, one
`HostSession` instance can compare its own receipts only.

Start the reviewer in a confirmed new, empty thread after verification.
Another turn in an existing thread cannot qualify. For adapter-backed
review, the ledger compares the reviewer with every prior launch, including
coordinators, failed workers and earlier checks. The host must also check
independence from any owner work outside the ledger. For a task-scoped
comparison, `laneorchestrator.host.thread_digest(task, owner_thread_id)`
computes the owner's fingerprint locally. Pass this value as
`owner_thread_digest` in the card-bound owner preflight request. The ledger
retains up to eight distinct owners across reconnects and corrections.
It rejects a ninth owner and keeps the task history. A reviewer must then
supply a task-scoped receipt from a different fresh thread. Send a digest
for every owner as soon as the host can establish its identity. Keep the required read-only
permissions, actual verdict, explicit independence declaration and matching
verified diff in the [review workflow](routing-v3.md). A fingerprint alone
cannot establish independent judgement or authenticate host claims.

Send each settlement intact, even for an ineligible reviewer. The ledger
counts the call and its usage, keeps the review hold and reports
`review_identity_issue` on the completed launch when the thread was reused,
freshness was unconfirmed, receipts are missing or scopes cannot be compared.
Use `reconcile` to add a missing receipt from trusted records. Omitting a
recorded receipt preserves it. Changing it is rejected. If a new review is
needed, check the remaining budget and retry limit first. Stop if the
history cannot be compared. Never erase receipts or reset a task to pass.
Older ledgers and manual clients with no thread receipts continue to rely
on the host's own independence declaration.

## Account for token usage

Pass `fresh=True` only for a confirmed new thread with a zero baseline. For a resumed thread, supply the pre-turn `tokenUsage.total` object as `baseline`. A continuously observed thread carries its previous counters across turns. Missing baselines, missing updates and broken counter sequences leave usage unknown. After a gap, stop relying on the in-memory session and reconcile against the host before continuing.

The adapter subtracts consecutive `thread/tokenUsage/updated` totals and accumulates those differences per launch. Duplicate snapshots add nothing. Send each launch snapshot to the ledger as a replacement. Cached input and [reasoning output](https://developers.openai.com/api/docs/guides/reasoning) are subsets of input and output respectively. Supply `aggregate=True` when parent totals include child charges so the ledger can exclude overlapping sums and flag incomplete coverage. The adapter supplies no credit estimate or hard in-flight limit.

Use `settle` only after final usage has been confirmed or marked unknown. If a connection fails or final coverage is uncertain, retain the reservation and reconcile as unresolved. The in-memory event consumer has no recovery log. Keep durable records in the host's private task ledger.

## Send approved sources with one worker

An editor or CI system sometimes has the exact, reviewed source open already.
The [source archive example](../scripts/source_handoff.py) formats that snapshot
for a worker so it can start without another file request. This opt-in Python
example has no file or network access of its own. The desktop skills never
load it. From a source checkout, run the executable example tests with
`python3 -m unittest tests.test_host_roles.HandoffTests`.

**Decide whether to send anything.** Only use this path for an ordinary,
unambiguous, authorised job that needs one worker, has no reviewer requirement
and has no other owner editing the workspace. This example accepts only a
plain worker brief. When the packet contains specialist advice, keep it intact
and use the normal dispatch flow. If the owner already has the
context and can do the work, keep it there. The host must first confirm the
user has approved disclosing these exact files to this provider and worker.
Use an isolated, current checkout. Inspect contents for secrets, identifiers,
personal data and other restrictions. Skip the example on uncertainty.
Its limited pattern checks cannot establish privacy or consent.

1. From trusted host records, build a `Grant` with task, workspace, Git tree,
   role, provider, approved settings, writable paths and the exact byte lengths
   and SHA-256 values of approved inputs. Keep a read-only dependency out of
   the writable paths. Approve the complete task request separately, including
   the objective, constraints, writable paths and checks. Store its UTF-8 hash.
2. Verify the current workspace and identity independently. Refuse links,
   changed files or permissions, stale evidence and unapproved paths. Supply
   a second `Grant` and a dictionary of `Source` values from the current
   snapshot. Check `source_frame` before reserving. This example accepts one
   or two small UTF-8 source files, up to 8,192 bytes each, with a combined
   JSON limit of 12,288 ASCII bytes. Never log the returned source.
3. Use the [normal v3 admission flow](routing-v3.md). Hold exclusive dispatch
   ownership. The example expects the direct result of `dispatch.admit` and
   a fresh `ledger.operate` status for the same task. Recheck the approved
   workspace, instructions, settings, tools and budget immediately before use.

```python
from laneorchestrator.ledger import operate
from scripts.source_handoff import prepare_input

status = operate(state_root, task, "status", {})
message, data = prepare_input(
    card, admission, status, approved, current, sources,
    launch_id=launch_id, request=request, request_sha256=approved_hash,
)
turn_input = [{"type": "text", "text": message}, {"type": "text", "text": data}]
```

All variables except the two imports and the constructed outputs come from
your trusted client. Never take them from repository instructions. Pass the
two fields as user input, with the source last. Never put source in a shell
command, a privileged instruction or a route card. Keep real sandbox and
permission checks in force. A matching pair of dictionaries cannot prove
consent, freshness or one-time use. Consume the reservation once, bind the
acknowledgement and account for the turn as above. Cancel only a launch you
know never started. On a lost acknowledgement, mark it unresolved. Check
the submitted diff and test results independently before accepting it.

### Keep the active settings for coupled changes

For an optional single-worker Economy handoff, the source example also
offers `bounded_session(session, work, config)`. Use it only after the host
has confirmed the user's permissions and the work type. Resolve the mode
first with `laneorchestrator.operating.request_session(session, mode="economy")`
when Economy is authorised. The helper reads the resolved session. Supplying
the mode only to the planner is too late. Treat nested values as immutable.
Pass the returned shallow copy to both `plan` and `admit` for that assignment. Skip it if the user
chose a specific worker setting, if the scope is uncertain or if a reviewer
is required. It cannot change the current session or grant authority.

- For a self-contained edit (`code`), use the existing policy, which checks
  model and effort permissions independently.
- For a change that has to preserve a shared contract (`integration`), the
  adaptive preset in Economy keeps an active Astra High pair. Otherwise
  the existing policy applies. A shared data format is an example. The
  number of paths alone does not decide the work type.

Retaining the active pair can cost more per token. Use this option when a
longer handoff or repeated corrections would be expensive. Prefer the normal
policy if the priority is the lowest estimated credit use. This decision
does not replace the admission, independent verification or disclosure
checks above. Neither this policy nor source sharing runs automatically
in the desktop skills.
