---
quick_id: 261203-zip-range-review-fixes
title: Correct deterministic ZIP name validation and suffix archive ranges
status: in_progress
created: 2026-12-03
---

# ZIP review fixes

## Plan

1. Reject actual NUL characters in deterministic ZIP entry names.
2. Give the existing single-range archive parser the same valid suffix-range
   semantics as the established file-range parser, while retaining 416 for
   malformed, zero-length and unsatisfiable ranges.
3. Preserve the reviewed Phase 56 research clarification, run only targeted
   compile and static checks plus the existing dev-start smoke, then record the
   result in this quick task and STATE.
