# Demanding change: event-stream recovery

## Request

> `$laneorchestrator Fix stream recovery after reconnects. Prevent duplicate events and checkpoint gaps.`

## What makes this demanding

Inspection shows replay ordering, deduplication and checkpoint persistence interact. A crash between applying an event and advancing the cursor could lose work or apply it twice. The owner first maps those state transitions and determines the transaction boundary.

## Reserve review before editing

With [routing v3](../routing-v3.md), the owner confirms that a fresh independent reviewer is available and reserves capacity for the review. If only one launch remains, the owner can implement directly and keep that launch for review. If the review cannot be secured, stop at diagnosis.

Suppose the active model is `gpt-6.3-astra` with `high` thinking. A separate `recovery` worker and `critical_review` reviewer both inherit those settings. If only effort changes are authorised, the worker can use `xhigh` while the reviewer keeps `high`, subject to host support.

## Verification and stopping conditions

Exercise reconnect replay, duplicate delivery and failure at the checkpoint boundary. Check that event effects and cursor advancement have the intended transactional behaviour. A diagram or happy-path unit test alone cannot establish crash safety.

Give the reviewer the original criteria, the verified final diff, its SHA-256 and the test evidence. If the existing persistence layer cannot provide the required guarantee, report the gap and revise the design. The reviewer must reject a patch whose evidence does not support the guarantee.

The [v0.6.0 film](https://github.com/KarthikRamesh9149/laneorchestrator/blob/v0.6.4/docs/assets/laneorchestrator-product-demo.mp4) illustrates the replay hazard and what the reviewer needs. See [live validation](../live-validation.md) for separate execution evidence. The older credential-rotation payload remains in [legacy examples](legacy/high-risk-change.md).
