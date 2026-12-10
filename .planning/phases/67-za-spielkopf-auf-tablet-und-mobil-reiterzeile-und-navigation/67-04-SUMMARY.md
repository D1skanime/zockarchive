---
phase: 67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
plan: "04"
subsystem: ui
tags: [vue, responsive-layout, game-details, hero]
requires:
  - phase: 67-01
    provides: responsive detail capabilities and semantic geometry tokens
provides:
  - Page-local Game Details scale and frame aliases
  - CSS-driven 900px head composition and large-tier Hero frame
affects: [game-details, hero, responsive-layout]
tech-stack:
  added: []
  patterns:
    - Page-local custom-property scale scope
    - CSS-owned Hero frame constraints without logo measurements
key-files:
  created:
    - .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation/67-04-SUMMARY.md
  modified:
    - frontend/src/v2/views/gameDetails.css
    - frontend/src/v2/components/GameDetails/GameHeroHead.vue
    - frontend/src/v2/components/GameDetails/GameHeroBanner.vue
    - frontend/src/v2/components/GameDetails/useHeroStageGeometry.ts
key-decisions:
  - The Game Details scale remains local and derives its content frame only from central responsive capabilities.
  - Wide Hero artwork uses the local frame in CSS while the media composable remains logo-agnostic.
completed: 2026-12-10
---

# Phase 67 Plan 04: Local Game Details scale and focused wide Hero Summary

**Game Details now owns its responsive scale scope, 900px head boundary, and frame-aligned wide Hero without measuring logo geometry in JavaScript.**

## Accomplishments

- Added local frame, type, cover, logo-frame, and gap aliases that activate the approved 1.2 and 1.7 tiers only when their width and height capabilities are both active.
- Kept the 900px two-column layout bounded with `min-width: 0`, while stacked layouts use the explicit `detail-stacked` capability.
- Kept the Hero media lifecycle and focus path intact, with wide, tall screens constraining only the sharp stage to the centered content frame and retaining the viewport-wide blurred backdrop.
- Increased the stacked Hero-logo overlap through normal-flow CSS, removing the independent empty-strip reservation without DOM or logo measurements.

## Task Commits

1. **Tasks 1 and 2: Scope detail geometry and frame the focused Hero** - `c65d538d3` (feat)
2. **Token-source correction: derive detail aliases from central vocabulary** - `7f408f073` (fix)

## Validation

- `trunk check src/v2/views/GameDetails.vue src/v2/views/gameDetails.css src/v2/components/GameDetails/GameHeroHead.vue src/v2/components/GameDetails/GameHeroBanner.vue src/v2/components/GameDetails/useHeroStageGeometry.ts` passed.
- `npm run typecheck` was started twice, but the execution environment ended each run at its 30-second command window before it produced a final status. It is intentionally not represented as a passing check and must be re-run by the phase coordinator.
- No tests, browser automation, screenshots, providers, Docker, database, or data-library actions were run.

## Deviations from Plan

### Execution grouping

- The two tightly coupled geometry tasks were committed together because the page aliases and their Hero consumers must land atomically to avoid an intermediate stage referencing absent page-local variables.

### Auto-fixed Issues

**1. [Rule 1 - Bug] Removed duplicated dimensions from page-local aliases**
- **Found during:** Post-commit implementation review
- **Issue:** The first alias implementation repeated dimensions already owned by central tokens.
- **Fix:** Derived aliases directly from the central vocabulary and passed them explicitly to the page grids, preserving the later `CoverColumn` and `GameHeader` ownership boundary.
- **Files modified:** `frontend/src/v2/views/gameDetails.css`, `frontend/src/v2/components/GameDetails/GameHeroHead.vue`
- **Commit:** `7f408f073`

## Known Stubs

None.

## Self-Check: PASSED

- The four modified production files exist and are present in commits `c65d538d3` and `7f408f073`.
- The scoped Trunk check completed without findings.
