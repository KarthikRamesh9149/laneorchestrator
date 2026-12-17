# CLI workflow: project pagination

## Request

> `$laneorchestrator Add project pagination and update the typed client. Reuse our existing cursor format and response fields.`

## Divide the work

The owner finds a shared cursor helper and a known page-response contract. With [routing v3](../routing-v3.md), it can propose two independent assignments once the contract is clear and the host can isolate writes.

| Responsibility | Owner | Checks |
| --- | --- | --- |
| Backend endpoint | Backend specialist in `src/projects.py` | Reuse the cursor helper and reject invalid cursors |
| Typed client | Client specialist in `client/projects.ts` | Decode the existing page shape and stop on the last page |
| Integration | Current owner | Check both sides agree on the contract |

If the current session uses `gpt-6.3-astra` with `high` thinking, both specialists inherit those settings by default. Reserve capacity for any required review before editing and each worker launch before dispatch. If the contract changes or ownership overlaps, the owner sequences the remaining work.

## Expected result

The endpoint and client agree on cursor validation, page items and `next_cursor`. Verification covers an empty page, invalid cursor and last-page termination. The owner integrates the results and supplies the verified diff and evidence to any required independent reviewer.

The [v0.6.0 film](https://github.com/KarthikRamesh9149/laneorchestrator/blob/v0.6.4/docs/assets/laneorchestrator-product-demo.mp4) illustrates the same separation of ownership with a report filter. See [live validation](../live-validation.md) for separate execution evidence.
