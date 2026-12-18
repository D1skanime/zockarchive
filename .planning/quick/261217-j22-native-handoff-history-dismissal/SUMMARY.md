---
quick_id: 261217-j22
status: complete
---

# Allow safe native-handoff history removal

## Implementation

Dismissal now permits a closed native-browser handoff only when the latest
attempt failed with `native_browser_outcome_unknown`; it does not assert local
completion, durability, or verification. Queued, active, and ordinary failed
entries remain protected. When an active order is used for a new download,
history-hidden entries are restored before the queue maps immutable manifest
entries, preventing a missing-order-entry failure after partial removal.

## Verification

- Focused `trunk check`, targeted Python compilation, frontend typecheck and
  production build passed.
- No tests or test suites ran before Live-UAT.
- Root owns deployment and authenticated desktop/mobile Live-UAT in the
  already open browser. The agent did not create test resources, access
  credentials, or run the central adapter.
