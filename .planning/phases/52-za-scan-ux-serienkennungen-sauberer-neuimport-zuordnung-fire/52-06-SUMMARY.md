---
phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire
plan: "06"
subsystem: frontend
tags: [vue, typescript, optimistic-concurrency, manual-match, accessibility]
requires:
  - phase: 52-05
    provides: Typed `scan_replaced_version` conflict evidence and canonical version.
provides:
  - One bounded manual-match replay after a server-approved scan replacement.
  - Visible, localized conflict feedback that keeps the selected match open for review.
affects: [MATCH-52, manual-match, rom-metadata]
tech-stack:
  added: []
  patterns:
    - A client replay requires both the typed server reason and an unchanged freshly loaded canonical version.
    - Provider-media publication conflicts remain separate from stale-scan recovery.
key-files:
  created:
    - frontend/src/v2/composables/useScanReplacementRecovery/index.ts
  modified:
    - frontend/src/v2/components/Dialogs/MatchRomDialog.vue
key-decisions:
  - "Retry only when the typed conflict and fetched canonical timestamp match exactly."
  - "Keep the dialog, selected candidate, query, locale, and chosen media intact for every unsuccessful outcome."
patterns-established:
  - "Keep scan-version conflict classification in a focused v2 composable instead of growing the match dialog."
requirements-completed: [MATCH-52]
duration: 14min
completed: 2026-11-27
---

# Phase 52 Plan 06: Bounded Manual Match Recovery Summary

**Manual matches now refresh and replay exactly once after a proven completed scan replacement, while all other conflicts remain visible and non-destructive.**

## Performance

- **Duration:** 14 min
- **Started:** 2026-11-27T13:11:00Z
- **Completed:** 2026-11-27T13:25:39Z
- **Tasks:** 2/2
- **Files modified:** 2

## Accomplishments

- Classified only the generated `scan_replaced_version` response for stale-scan recovery.
- Refreshed the canonical ROM and retried the unchanged selection only when its fetched version exactly matched the server-approved version.
- Kept every genuine conflict open in the dialog with localized, accessible alert feedback and without introducing locale keys.

## Task Commits

1. **Task 1: Add one classified stale-scan recovery path** - `45e43da79` (feat)
2. **Task 2: Present classified outcomes with existing localized feedback** - `3ebcd998e` (feat)

## Files Created/Modified

- `frontend/src/v2/composables/useScanReplacementRecovery/index.ts` - Owns typed conflict recognition, canonical refresh, and exact-version validation.
- `frontend/src/v2/components/Dialogs/MatchRomDialog.vue` - Replays only the approved selection once and renders accessible localized conflict feedback.

## Decisions Made

- The client validates the freshly fetched timestamp against the typed response before it retries, so a second competing mutation cannot be overwritten.
- Provider-media conflict recovery continues to use `useOwnedMediaRefresh`; it is not treated as a stale scan.
- No architecture documentation changed because no public API, route, or shared application data flow changed. The focused composable documents its recovery invariant at its ownership boundary.

## Deviations from Plan

None - plan executed exactly as written. The focused recovery composable is the plan-prescribed extraction that keeps the dialog within its responsibility boundary.

## Issues Encountered

- The production build emitted existing warnings for legacy `:deep()` styles, large chunks, and a third-party `eval`. It completed successfully and no warning was introduced by this plan.
- The installed GSD state helpers still target the historical Phase 48 cursor and rejected the documented metric signature, so no inaccurate Phase 48 state update was retained. Plan completion is recorded by this summary and the Phase 52 roadmap progress.

## Verification

- PASS: `cd frontend && trunk check src/v2/components/Dialogs/MatchRomDialog.vue src/v2/composables/useScanReplacementRecovery/index.ts`
- PASS: `cd frontend && npm run build`
- PASS: `git diff --check`
- NOT RUN: Tests and browser automation, as prohibited by the Phase 52 validation contract.

## Known Stubs

None.

## Next Phase Readiness

- Human UAT can verify one completed-scan replacement replays the preserved selection and all other conflicts stay open for review.
- No stack, NAS, runtime data, browser automation, or locale changes were used.

## Self-Check: PASSED

- Confirmed the dialog, focused recovery composable, and summary exist.
- Confirmed task commits `45e43da79` and `3ebcd998e` exist in Git history.

*Phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire*
*Completed: 2026-11-27*
