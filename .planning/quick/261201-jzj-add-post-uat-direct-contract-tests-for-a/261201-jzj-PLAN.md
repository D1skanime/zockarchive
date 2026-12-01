---
quick_id: 261201-jzj
title: Add post-UAT direct Scan contracts
status: planned
created: 2026-12-01
---

# Quick Task 261201-jzj: Post-UAT direct Scan contract tests

## Goal

Add focused, direct logic tests for the human-accepted Scan selection and scan
request behavior without modifying production code.

## Acceptance criteria

1. The ZASelect selection hook proves a per-item removal preserves all other
   selected and foreign values, and its clear path preserves foreign values.
2. The Scan view hook proves a single selected platform reaches the existing
   operation request as exactly one filesystem platform scope, while an invalid
   media-only selection prevents submission and uses the existing error path.
3. Only test files and GSD artifacts change. Run only the new and directly
   affected test files, TypeScript checking, and scoped linting.

## Tasks

### 1. Test selection state handlers directly

**Files:** `frontend/src/v2/lib/forms/ZASelect/useZASelectSelection.test.ts`

**Action:** Exercise the composable handler functions without pointer or click
simulation. Cover targeted removal and clear behavior with values owned by the
current select plus values owned by a sibling select.

**Verify:** The emitted model values contain only the expected retained values
and no menu-opening or rendering behavior is asserted.

### 2. Extend direct Scan request-hook coverage

**Files:** `frontend/src/v2/views/ScanCollection.test.ts`

**Action:** Use the existing view harness to call the scan handler directly.
Assert the single-platform request scope, plus the invalid media-only scope
error path that prevents a request.

**Verify:** The mocked operation start receives the precise filesystem scope,
and rejected readiness leaves it uncalled with an error state.

### 3. Verify and record the post-UAT tests

**Files:** `.planning/STATE.md`,
`.planning/quick/261201-jzj-add-post-uat-direct-contract-tests-for-a/261201-jzj-SUMMARY.md`

**Action:** Run only the two directly affected frontend test files, then
TypeScript and scoped lint checks. Record actual results and preserve the
separate full-regression responsibility of ki-run.

**Verify:** All targeted checks pass and no product source path is modified.
