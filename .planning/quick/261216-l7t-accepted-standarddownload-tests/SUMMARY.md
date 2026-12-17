---
quick_id: 261216-l7t
job_id: 261214-67de
status: complete
date: 2026-12-16
---

# Accepted standard-download behavior tests

## Implementation

- Added direct queue coverage for retrying a selected original with its public
  order-entry ID before native handoff, and for a stale manifest error that is
  propagated without a claim or handoff.
- Added direct store coverage for clearing the global download overview through
  the persistent server history, followed by its authoritative reloaded list.
- Product code, browser automation, render snapshots, and click simulation
  remain unchanged.

## Verification

- `npm exec vitest run src/v2/stores/downloadOrders.test.ts src/v2/composables/useBrowserDownloadQueue/index.test.ts` passed, 22 tests.
- `npm run typecheck` passed.
- Scoped `trunk check --no-fix` passed for both touched test files.

Only the new and directly affected test files were run. The full regression
remains owned by ki-run.
