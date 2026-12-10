---
quick_id: 261210-jq3
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
title: Update the accepted ScreenshotsTab responsive layout test contract
status: complete
completed: 2026-12-10
---

# Update the accepted ScreenshotsTab responsive layout test contract

## Cause and correction

The only newly failing regression assertion was obsolete. It required a
literal three-column Overview declaration in `ScreenshotsTab.vue`, but accepted
Phase 67 behavior keeps that three-column default through
`--r-det-overview-shot-columns` and sets the value to four in
`gameDetails.css` only when `wide-1` and `tall` are both active.

`ScreenshotsTab.test.ts` now verifies both ownership layers. It requires the
component's token default of three, the height-qualified wide-tier override of
four, and the unchanged two- and one-column small-screen rules. No product
file or unrelated test changed.

## Verification

- `./node_modules/.bin/vitest run src/v2/components/GameDetails/ScreenshotsTab.test.ts` passed: 1 file, 2 tests.
- Scoped `trunk check frontend/src/v2/components/GameDetails/ScreenshotsTab.test.ts` passed.
- `git diff --check` passed.

The initial root-level `npx` invocation could not use the read-only global npm
cache and was immediately replaced with the checked-in frontend Vitest binary.
No test suite was run.
