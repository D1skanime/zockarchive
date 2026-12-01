---
quick_id: 261201-jzj
status: complete
completed: 2026-12-01
commit: fa5d0a002
---

# Quick Task 261201-jzj: Post-UAT direct Scan contract tests

## Result

Added direct post-UAT tests without changing production code:

- `useZASelectSelection.test.ts` calls the selection handlers directly. It
  proves that removing one platform leaves other selected values and values
  owned by a sibling selector intact, does not invoke the menu-close callback,
  and that clear preserves sibling values.
- `ScanCollection.test.ts` calls `useScanView().scan()` through the existing
  hook harness. It proves that one selected platform creates exactly one
  filesystem-scoped quick-scan request, while an unknown media-only platform
  prevents submission and uses the established snackbar error path.

No click, pointer, mouse, snapshot, or render tests were added. No production
source file changed.

## Verification

- `npx vitest run src/v2/lib/forms/ZASelect/useZASelectSelection.test.ts src/v2/views/ScanCollection.test.ts src/v2/composables/useScanSelectionSummary/index.test.ts`: passed, 15 tests in 3 files.
- `npm run typecheck`: passed.
- Scoped `trunk fmt` and `trunk check`: passed.

No full test suite was run. The complete regression remains the responsibility
of ki-run after this commit.
