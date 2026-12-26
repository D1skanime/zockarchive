---
quick_id: 261226-lcm
status: incomplete
---

# Quick task summary: Repair provider-attribution result persistence

The Live-UAT failure was confirmed from the redacted worker error: response-only
`decision_attribution` was forwarded to the `ScanOperationItem` ORM constructor.
The result recorder now excludes every checkpoint-backed projection fact from
ORM values while storing the supplied checkpoint unchanged. This applies to
both item creation and update, retaining decision attribution and media
publication for the existing response projection.

`docs/BACKEND_ARCHITECTURE.md` records the checkpoint ownership boundary.
Focused Python compilation, scoped Trunk, and whitespace validation passed. No
tests were added or run.

The required isolated rescan and desktop/mobile browser checks remain open. The
central `ki-run uat` adapter explicitly refuses execution from inside the active
KI job, and this task did not bypass that deployment boundary. The prior
schema-2 package import evidence remains untouched.
