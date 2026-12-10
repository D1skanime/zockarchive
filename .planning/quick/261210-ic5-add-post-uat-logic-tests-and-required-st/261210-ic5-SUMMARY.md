---
quick_id: 261210-ic5
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
title: Add post-UAT logic tests and required Storybook stories
status: complete
completed: 2026-12-10
---

# Add post-UAT logic tests and required Storybook stories

## Result

Following accepted Live-UAT, this Quick task changed only tests, Storybook
stories, and planning records. No product code changed.

`PrevNextNav.test.ts` now invokes the bound navigation action handler directly,
without pointer or mouse simulation. It verifies direct-platform API arguments,
query-preserving previous/next routing, gallery-owned neighbours without an API
call, stale platform response rejection, and the failed-request empty state.
`tabNavigation.test.ts` verifies direct keyboard target resolution across all
eight Game Details tabs, including wrapping and Home/End endpoints.

## Storybook

- Updated base primitive: `ZATabNav` gains a scaled Game Details tab story,
  documenting the existing `--r-tab-nav-scale` contract.
- Updated composite: `GameDetailTabRow` gains an eight-tab narrow-frame story,
  documenting the existing reachable horizontal rail.
- No base or composite component was newly created in this task. The prior
  Phase 67 conversion continues to use `ZATabNav` and `ZABtn`.
- Deliberate feature CSS remains in `GameDetailTabRow.vue` for the page-owned
  non-interactive fade and the breakpoint-selected neighbour presentation;
  tab and button semantics stay in the existing ZA primitives.

## Verification

- `npx vitest run src/v2/components/GameDetails/PrevNextNav.test.ts src/v2/lib/primitives/ZATabNav/ZATabNav.test.ts src/v2/lib/primitives/ZATabNav/tabNavigation.test.ts` passed: 3 files, 10 tests.
- `npm run typecheck` passed.
- Scoped `trunk check` for the two tests and two story files passed.
- `git diff --check` passed.

No full test suite, browser test, snapshot test, click simulation, or product
code change was performed. The full regression remains owned by ki-run.
