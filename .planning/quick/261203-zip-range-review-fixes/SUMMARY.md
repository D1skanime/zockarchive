---
quick_id: 261203-zip-range-review-fixes
title: Correct deterministic ZIP name validation and suffix archive ranges
status: complete
completed: 2026-12-03
---

# ZIP review fixes completed

`DeterministicZipEntry` now rejects an actual NUL character in a ZIP entry
destination. The archive attachment single-range parser now accepts valid
suffix ranges (`bytes=-N`) and continues to return 416 for malformed,
zero-length, empty-representation and unsatisfiable ranges.

The Phase 56 research clarification was reviewed and retained: it records the
implemented fail-closed evidence gates and keeps browser resume as outstanding
human UAT, rather than claiming unperformed browser evidence.

Targeted bytecode compilation and `trunk check` completed without findings.
The already-running dev container remained healthy; `/platforms` and
`/api/heartbeat` both returned HTTP 200. No test suite or full regression was
run.
