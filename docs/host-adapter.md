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

session = HostSession("session-1")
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

## Account for token usage

Pass `fresh=True` only for a confirmed zero baseline. For a resumed thread, supply the pre-turn `tokenUsage.total` object as `baseline`. A continuously observed thread carries its previous counters across turns. Missing baselines, missing updates and broken counter sequences leave usage unknown. After a gap, stop relying on the in-memory session and reconcile against the host before continuing.

The adapter subtracts consecutive `thread/tokenUsage/updated` totals and accumulates those differences per launch. Duplicate snapshots add nothing. Send each launch snapshot to the ledger as a replacement. Cached input and [reasoning output](https://developers.openai.com/api/docs/guides/reasoning) are subsets of input and output respectively. Supply `aggregate=True` when parent totals include child charges so the ledger can exclude overlapping sums and flag incomplete coverage. The adapter supplies no credit estimate or hard in-flight limit.

Use `settle` only after final usage has been confirmed or marked unknown. If a connection fails or final coverage is uncertain, retain the reservation and reconcile as unresolved. The in-memory event consumer has no recovery log. Keep durable records in the host's private task ledger.
