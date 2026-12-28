---
phase: quick
plan: 261228-wmh
wave: 1
depends_on: []
---

# Review recovery and reservation fixes

Persist the digest of the exact bounded checkpoint recovery facts, leaving full facts on the normal outbox path. Preserve fail-closed handling when the checkpoint has no recovery facts. Lock case rows in stable ID order before applying or undoing selection reservations, preserving snapshot checks and conflict reporting. Document the contracts.

Run scoped static checks and build/typecheck without adding or running tests. Inspect the affected user flow in the available development browser, without contacting outside providers. Record actual evidence and commit on the job branch.
