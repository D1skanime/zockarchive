---
quick_id: 261207-p3k
status: complete
date: 2026-12-07
---

# Add direct Phase 62 post-UAT regression tests

## Implementation

- Added direct provider-media admission and truthful outcome tests, including
  provider ordering, active reuse, and suppression without provider I/O.
- Added direct ScreenScraper association contracts for exact-title matching,
  Diablo IV versus Diablo II rejection, unlink isolation, and unchanged-ID
  no-lookup behavior.
- Added Hero storage, selection, upload-limit, middleware, outcome-summary,
  and frontend mutation/composable contracts. The frontend tests call
  composables directly through no-render harnesses and contain no event or
  snapshot assertions.
- No product source, API contract, locale, Storybook story, browser test, or
  production resource changed. ZA has no Team4S component-story obligation in
  this task, so no Storybook file was added.
- The private PC Cover provenance display helper remains unexported. Its
  response-backed target contract is preserved by accepted UAT rather than a
  render test, as product exports and component interaction tests are out of
  scope.

## Verification

- `npm exec vitest run src/v2/utils/providerMediaOutcomes.test.ts
  src/v2/components/GameDetails/useOwnedMediaMutation.test.ts
  src/v2/components/GameDetails/useHeroMedia.test.ts
  src/v2/components/GameDetails/useLogoMedia.test.ts` passed, 4 files and 12
  tests.
- `npm run typecheck` passed.
- The two new provider admission tests each passed in their isolated direct
  invocation, and the ScreenScraper test file passed, 3 tests.
- `trunk check --no-fix` over the nine new or directly affected test files
  passed.
- The authorized disposable MariaDB runner covered all five affected backend
  files: its first aggregate pass reported 144 passed plus two stale endpoint
  response-shape expectations. Both contracts were corrected only in
  `test_media.py`; their focused Phase-34 rerun passed with cleanup and source
  immutability confirmed. This was not a timeout or a product-code defect.
- The authorized database harness command used:
  `python3 backend/tools/phase34.py backend --dialect mariadb --timeout 300
  <affected test files>`. No target environment override, Docker workaround,
  provider access, or browser action was used. The later ki-run regression
  remains the authoritative full-harness execution.

## Self-Check: PASSED

Only `backend/tests/**`, `frontend/src/**/*.test.ts`, and planning artifacts
are included. No tracked file deletion is present.
