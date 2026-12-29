---
phase: quick
plan: 261229-iqn
status: complete
completed: 2026-12-29
---

# Preserve scan review diagnostics

The resolver attaches bounded facts to the scan input and the unidentified-ROM reconstruction transfers them. The final `merge_scan_rom` returns the independently loaded ORM instance from `add_rom`; binding that instance without transferring transient fields meant the canonical completion received no facts, so the item recorder had nothing to enqueue. The scan now transfers the established safe fields to that returned instance before binding completion. Provider decisions, deny/fallback and size bounds are unchanged. Candidate-free classification now requires the explicit `no_compatible_candidate` reason; unavailable state is not presented as a confirmed miss.

A disposable synthetic GB no-candidate decision used the real resolver, identification/completion orchestration and item recorder with an ORM-return replacement, fake session and provider-free stubs. It demonstrated the missing attributes at the object boundary, the bounded checkpoint and full payload reaching the recorder, one outbox object being enqueued, and distinct unavailable-state classification. It did not access the Dev database, providers, filesystem games or a live scan.

Scoped Trunk, Python compilation, frontend typecheck and production build passed. No tests, browser UAT, NAS scans or 100k/500k runs were started. Root owns the bounded Dev acceptance after technical handoff.
