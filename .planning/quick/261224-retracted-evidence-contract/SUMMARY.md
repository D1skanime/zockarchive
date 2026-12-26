---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Tombstone-only retraction DTO contract summary

Schema-2 validation now rejects a `retracted_evidence_key` on both `active`
and `conflicted` evidence. Only `tombstoned` evidence can carry a portable
withdrawal request, matching the read-side suppression policy.

The metadata-catalog and backend architecture documentation now make this
input boundary explicit.

Verification passed: focused Python `compileall` with bytecode cache under
`$TMPDIR`, scoped `trunk fmt`, `trunk check --no-fix`, and `git diff --check`.
No tests, runtime, browser, provider, database, Docker, NAS, or deployment
action ran.
