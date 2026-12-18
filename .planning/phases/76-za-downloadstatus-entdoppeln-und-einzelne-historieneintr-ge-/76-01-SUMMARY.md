---
phase: 76-za-downloadstatus-entdoppeln-und-einzelne-historieneintr-ge-
plan: "01"
status: complete
---

# Phase 76 Plan 01 Summary

Added durable individual dismissal to the existing user-scoped download-order
history lifecycle. `DownloadOrderEntry.dismissed_at` preserves the record and
is backed by migration `0167`. The protected endpoint locks owner order and
entry, rejects active claims, and hides the parent order only after its final
visible entry is dismissed. Serialization excludes hidden entries; claim cannot
reactivate one. The existing order-wide clear operation is unchanged.

Documentation now states that this is retained visibility metadata only, with
no source-file, browser-file or native-browser cancellation effect.

Verification: targeted Trunk check and Python compilation passed. No tests ran
before UAT. Alembic head discovery was not run because the required runtime
secret is intentionally unavailable in this checkout.
