---
quick_id: 261209-post-uat-hero-banner-contracts
type: execute
wave: 1
depends_on: []
files_modified:
  - frontend/src/v2/components/GameDetails/GameHeroBanner.test.ts
  - .planning/quick/261209-post-uat-hero-banner-contracts/SUMMARY.md
  - .planning/STATE.md
autonomous: true
---

# Quick Task Plan: Post-UAT Hero banner contracts

## Scope

Live-UAT is accepted. Add the remaining direct Hero-banner handler contracts
that were not covered by the earlier focus persistence and geometry tests.
The production correction after that test pass was CSS-only, so it has no new
handler, hook, endpoint, state, or error-path API to duplicate-test.

## Steps

1. Add direct `GameHeroBanner` handler tests for image and WebM intrinsic-size
   events, persisted/default focus application, and the unavailable-media error
   path. Do not simulate click or mouse input and do not add snapshots.
2. Re-run only `GameHeroBanner.test.ts`, `useHeroMedia.test.ts`, and
   `useHeroStageGeometry.test.ts`, then typecheck, build, scoped Trunk, and
   whitespace verification. Do not run a full suite.
3. Inventory Storybook: `HeroFocusPreview`, `GameDetailTabRow`, and
   `GameDetailSupportColumn` already have focused stories from the first
   post-UAT quick. The CSS-only mobile padding correction built or migrated no
   component, so no additional story is needed.

## Acceptance

- Image/video load handlers emit their real intrinsic dimensions.
- Stored focus and fallback focus reach the rendered Hero media.
- Error handling emits unavailable state without pointer simulation.
- Only test and planning artifacts change.
