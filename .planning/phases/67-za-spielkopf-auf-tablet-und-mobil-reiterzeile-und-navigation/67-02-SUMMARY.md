---
phase: 67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
plan: "02"
subsystem: ui
tags: [vue, app-shell, responsive-layout, navigation]
requires:
  - phase: 67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
    provides: Central width and height capabilities plus semantic detail-frame tokens
provides:
  - A centered AppNav content frame that preserves the viewport-wide navigation strip
  - Height-qualified wide navigation frames for all v2 routes
affects: [app-navigation, responsive-layout, game-details]
tech-stack:
  added: []
  patterns:
    - The global shell consumes only shared frame geometry, never page-local visual scaling
key-files:
  created:
    - .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation/67-02-SUMMARY.md
  modified:
    - frontend/src/v2/components/AppShell/AppNav.vue
key-decisions:
  - "The viewport-wide glass strip remains owned by AppNav, while only its inner grid is constrained and centered."
  - "Wide navigation uses the central frame geometry without importing Game Details typography, spacing, cover, or control aliases."
patterns-established:
  - "Global shell layout may consume the shared frame cap but must not adopt page-local scale aliases."
requirements-completed: [CONTEXT-67]
duration: 8min
completed: 2026-12-10
---

# Phase 67 Plan 02: Shared centered AppNav frame Summary

**AppNav now keeps its glass strip full width while centering all navigation controls in the ordinary and height-qualified wide content frames.**

## Performance

- **Duration:** 8 min
- **Completed:** 2026-12-10
- **Tasks:** 2/2
- **Files modified:** 1

## Accomplishments

- Constrained the inner navigation grid to the centered page frame and retained its internal gutters.
- Added min-width protection to the grid so narrow layouts cannot retain intrinsic horizontal overflow.
- Applied only the approved height-qualified 2400px and 3400px frame expansion to global navigation.

## Task Commits

1. **Task 1: Bound only the global navigation content to the shared frame** - `1c795308d` (feat)
2. **Task 2: Keep the shared-frame contract explicitly bounded** - no source change required after final review and production-build verification.

## Files Created/Modified

- `frontend/src/v2/components/AppShell/AppNav.vue` - centers the inner navigation grid within the shared ordinary and wide frame caps.

## Decisions Made

- Kept `.r-v2-nav-bar` viewport-wide so the existing transparent and glass behavior remains unchanged.
- Used only central frame geometry for wide tiers, leaving navigation height, typography, controls, and all route-local scales unchanged.

## Deviations from Plan

None - plan executed exactly as written.

## Validation

- `npm run typecheck` passed.
- `trunk check src/v2/components/AppShell/AppNav.vue` passed.
- `npm run build` passed.
- The build repeated existing warnings for legacy `:deep` selectors, large chunks, and a third-party direct `eval`; this plan did not modify those sources.
- No tests, browser automation, screenshots, provider calls, Docker, or database actions were run.

## Known Stubs

None.

## Next Phase Readiness

Game Details can consume its local large-screen scale independently while every v2 route receives only the shared navigation frame expansion.

## Self-Check: PASSED

- `frontend/src/v2/components/AppShell/AppNav.vue` exists.
- Commit `1c795308d` exists in branch history.

---
*Phase: 67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation*
*Completed: 2026-12-10*
