---
phase: quick
plan: 261229-dh8
status: complete
completed: 2026-12-29
---

# Scoped review selection consistency

Selections no longer fail merely because the global generation, learning version or outbox watermark changes. The generation row remains locked to serialize projection updates. Current permissions, per-case revisions, direct current authority, and pending outbox/recovery work affecting selected identities remain checked. Filter-wide selections also recheck current membership and conservatively wait for unprojected work that could enter their stable platform/search scope. Checks are repeated between bounded apply chunks; case row locks and conditional undo remain in place. Missing authority fails closed.

Targeted disposable in-memory SQLite probes exercised the actual guard and scope queries: changed unrelated generation and pending unrelated outbox were accepted; a selected revision change, a selected pending diagnostic and a changed selected authority each produced a conflict; a new filtered match produced a conflict while a search-excluded pending ROM did not. This small probe is not evidence for production database concurrency or large-library performance.

Scoped Trunk, Python compilation, frontend typecheck, production build and diff checks passed. No test suite, scan or large load run was started. Desktop and mobile browser acceptance belongs to Root, per explicit user instruction. The human UAT checklist records the relevant scenarios.
