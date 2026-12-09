---
phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen
plan: "02"
subsystem: v2-game-details
tags: [hero-media, focus-point, i18n, permissions]
requires: [66-01]
provides: [per-owned-hero-focus-editor, localized-focus-controls]
affects: [GameDetails-media-management]
tech-stack: [Vue, TypeScript, vue-i18n]
key-files:
  created:
    - frontend/src/v2/components/GameDetails/HeroFocusPreview.vue
  modified:
    - frontend/src/v2/components/GameDetails/HeroSubtab.vue
    - frontend/src/v2/components/GameDetails/useHeroMedia.ts
    - frontend/src/locales/*/rom.json
decisions:
  - "Focus clicks are mapped only inside the object-fit contain media rectangle."
  - "Focus writes use the shared versioned mutation lifecycle and canonical refresh."
metrics:
  tasks_completed: 2
  tests_run: 0
  browser_checks: 0
---

# Phase 66 Plan 02: Hero Focus Editor Summary

Permitted editors can now persist a focal point for each owned Hero image or WebM, while every other user remains unable to expose or invoke the controls.

## Completed Work

- Added a permission-gated Hero focus preview with a visible default or saved marker.
- Mapped pointer input against the contained media rectangle, ignoring letterbox padding and clamping complete percentage pairs.
- Added labelled primitive-based controls for keyboard and gamepad use, including reset to the renderer default of 50%/30%.
- Routed save and reset through `setOwnedHeroFocus` and the existing versioned canonical-refresh mutation context.
- Added translated focus labels to `en_US` and all 17 peer ROM locales.

## Verification

- `git diff --check` passed for the Plan 02 component/composable files and locale files.
- No tests, locale scripts, typecheck, build, browser, Docker, or provider calls were run, as required before live UAT.

## Deviations from Plan

### Shared-index correction

During the locale commit, concurrent Plan 03 work entered the shared Git index. The accidentally included `useHeroStageGeometry.ts` and `tokens/index.ts` changes were immediately removed in corrective commits while preserving their working-tree content for Plan 03.

- `87b28b60a` removes the unrelated geometry file from the Plan 02 history.
- `ad9a16d44` removes the unrelated token diff from the Plan 02 history.

## Documentation

No architecture document changed. This plan adds a local GameDetails feature composite and reuses the existing owned-media mutation boundary without changing the documented frontend architecture.

## Self-Check: PASSED

- `HeroFocusPreview.vue` exists.
- Task commits `ff0886711` and `1d930c653` exist.
- Corrective commits preserve Plan 03 working files outside Plan 02 ownership.
