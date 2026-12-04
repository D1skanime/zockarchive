---
phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner
plan: 07
subsystem: frontend-owned-media
tags: [vue, v2, owned-media, logos, i18n]
requires: [59-04, 59-05, 59-06]
provides: [logo-candidate-management, detail-header-logo]
affects: [game-detail-media, game-detail-header]
tech-stack:
  added: []
  patterns: [canonical-refresh, version-conflict-recovery, accessible-image-fallback]
key-files:
  created: [frontend/src/v2/components/GameDetails/useLogoMedia.ts]
  modified: [frontend/src/v2/components/GameDetails/ArtworkSubtab.vue, frontend/src/v2/components/GameDetails/GameHeader.vue, frontend/src/v2/components/GameDetails/MediaManagement.stories.ts]
decisions:
  - "Logo candidates remain role-specific and have no artwork or background placement controls."
  - "An active logo is visual detail-header content only, with the game name as image alt and failure fallback."
metrics:
  tasks: 2
  completed: 2026-12-04
---

# Phase 59 Plan 07: Logo candidate UI Summary

**The existing owned-media interface now manages multiple provider or uploaded logo candidates, while only the active logo replaces the game-detail header title.**

## Accomplishments

- Regenerated frontend OpenAPI types from the local backend contract and added the typed active-logo mutation adapter.
- Added provider and upload provenance, multi-file logo upload, select, clear, preview, and confirmed deletion controls using existing permissions, conflict recovery, snackbars, and canonical refresh.
- Kept logo cards separate from artwork, screenshot, overview, and background placement actions.
- Rendered the authorized content URL in the detail header only, with semantic name alt text and textual fallback on absence or image failure.
- Added all locale keys and visual Storybook documentation for provider/upload candidates, active logo, long textual fallback, and both themes.

## Decomposition Review

`ArtworkSubtab.vue` remains above the preferred 500 logical-line target because it retains the pre-existing artwork manager and its full template. New logo mutation and upload lifecycle logic was extracted into `useLogoMedia.ts`, preserving one shared catalog API and avoiding a parallel manager.

## Verification

- `npm run generate` completed against a local temporary backend OpenAPI server.
- Locale parity and sorting checks passed.
- `npm run build` passed, with existing CSS `:deep` and dependency chunk/eval warnings.
- `npm run typecheck` was rerun after the final ref type correction but did not finish within the execution environment's 30-second command window.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Maintainability] Extracted logo mutation lifecycle from the existing media subtab.**
- **Found during:** Task 1
- **Issue:** Inlining candidate mutation flow would expand the existing subtab beyond the repository decomposition threshold.
- **Fix:** Added a focused composable that reuses the existing adapter, conflict recovery, refresh, confirmation, and snackbar contracts.

## Known Stubs

None.

## Self-Check: PASSED

- Generated API contract, UI files, locales, and this summary exist.
