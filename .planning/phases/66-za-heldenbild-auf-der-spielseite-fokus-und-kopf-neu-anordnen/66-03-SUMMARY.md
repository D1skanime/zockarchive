---
phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen
plan: "03"
subsystem: ui
tags: [vue, hero-media, intrinsic-layout, design-tokens]
requires:
  - phase: 66-01
    provides: Persisted nullable Hero focus coordinates in the generated media contract.
provides:
  - Intrinsic, reservation-bounded Hero-stage geometry for image and WebM media.
  - Shared focal rendering and blurred same-source continuation without alpha masks.
affects: [66-04, 66-05, game-details]
tech-stack:
  added: []
  patterns: [Measured media metadata activates presentation geometry only after successful rendering.]
key-files:
  created: [frontend/src/v2/components/GameDetails/useHeroStageGeometry.ts]
  modified:
    - frontend/src/v2/tokens/index.ts
    - frontend/src/v2/components/GameDetails/GameHeroBanner.vue
    - frontend/src/v2/components/GameDetails/GameHeroHead.vue
key-decisions:
  - "The sharp Hero stage always keeps the source aspect ratio and contains the source instead of cropping it."
  - "A complete stored focus pair is used for both sharp and decorative media layers, otherwise 50%/30% is used."
patterns-established:
  - "Hero renderers emit validated intrinsic dimensions, while the head owns the viewport-dependent stage style."
requirements-completed: [CONTEXT-66]
duration: 25min
completed: 2026-12-09
---

# Phase 66 Plan 03: Intrinsic Hero Stage Summary

**Measured image and WebM Hero stages preserve the full asset composition, apply durable focal coordinates, and use a soft blurred continuation outside the sharp stage.**

## Accomplishments

- Centralized the 270px detail-cover and Hero-stage constants in the v2 token source.
- Added guarded intrinsic geometry that caps the stage at 45dvh and retains a first-screen reservation.
- Replaced fixed-height, masked cover-cropping with `contain` rendering, identical image/WebM focus positioning, and a non-interactive 40px blurred backdrop.

## Task Commits

1. **Task 1: Define one tokenized intrinsic Hero-stage geometry contract** - `e3de2d37c` (feat)
2. **Task 2: Render focus-aware image and WebM stage layers without alpha masks** - `6db605eae` (feat)

## Files Created/Modified

- `frontend/src/v2/tokens/index.ts` - Adds semantic dimensions and presentation settings for the Hero stage.
- `frontend/src/v2/components/GameDetails/useHeroStageGeometry.ts` - Produces safe CSS custom properties only for valid intrinsic media.
- `frontend/src/v2/components/GameDetails/GameHeroBanner.vue` - Measures loaded media and renders focused sharp and blurred layers.
- `frontend/src/v2/components/GameDetails/GameHeroHead.vue` - Applies the shared stage style while retaining one desktop cover width.

## Decisions Made

- The decorative backdrop may use `cover`, while the sharp stage uses `contain` at the source ratio so it never removes heads or other artwork composition.
- Focus coordinates are accepted only as a complete pair and are clamped before reaching CSS. Incomplete or absent coordinates use the 50%/30% default.
- The stage becomes active only after image `naturalWidth`/`naturalHeight` or video metadata yields valid dimensions, so failed media cannot claim vertical space.

## Deviations from Plan

None - plan executed as specified.

## Issues Encountered

- A shared Git index race with the parallel Plan 66-02 executor briefly staged geometry and token changes in its commit. The concurrent executor removed those changes without losing the worktree state, and this plan committed them cleanly in `e3de2d37c`.
- The first pre-commit Trunk run returned an internal tool error while concurrent staging was active. A subsequent focused commit completed with Trunk reporting no issues.

## Verification

- `git diff --check -- frontend/src/v2/tokens/index.ts frontend/src/v2/components/GameDetails/useHeroStageGeometry.ts`
- `git diff --check -- frontend/src/v2/components/GameDetails/GameHeroBanner.vue frontend/src/v2/components/GameDetails/GameHeroHead.vue`

No tests, Storybook, browser automation, Docker, external provider calls, token generation, typecheck, lint, or build were run, per the pre-UAT phase constraint.

## Next Phase Readiness

Plan 66-04 can consume the stage custom properties while moving the two-column detail layout, tab row, and background layers. The current head still intentionally leaves those broader layout responsibilities to that plan.

## Self-Check: PASSED

- `e3de2d37c` and `6db605eae` are present on `ki/za-261209-ffff`.
- All four planned production files are present at their expected paths.

---
*Phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen*
*Completed: 2026-12-09*
