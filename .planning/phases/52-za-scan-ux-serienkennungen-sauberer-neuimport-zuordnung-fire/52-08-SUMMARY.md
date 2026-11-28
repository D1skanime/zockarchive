---
phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire
plan: "08"
subsystem: frontend
tags: [vue, browser-downloads, zip, placeholders, documentation]
requires:
  - phase: 52-05
    provides: Generated manifest attachment contract.
  - phase: 52-07
    provides: Authorized path-preserving manifest ZIP attachment.
provides:
  - One standard-browser manifest attachment handoff for selected folders.
  - Stable token-derived ZA glass fallback covers with preserved semantic marks.
  - Architecture ownership notes and an honest pre-UAT receipt.
affects: [DOWNLOAD-52, PLACEHOLDER-52, browser-downloads, v2-cover-surfaces]
tech-stack:
  added: []
  patterns:
    - Standard delivery hands off one server-authorized attachment; enhanced delivery retains per-member handling.
    - Fallback covers remain token-derived data URIs and only render after real artwork is absent.
key-files:
  created:
    - .planning/phases/52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire/52-VALIDATION.md
  modified:
    - frontend/src/v2/composables/useBrowserDownloadQueue/index.ts
    - frontend/src/v2/components/GameDetails/DownloadSelectionDialog.vue
    - frontend/src/v2/utils/covers.ts
    - docs/FRONTEND_ARCHITECTURE.md
    - docs/BACKEND_ARCHITECTURE.md
key-decisions:
  - "Use the generated standard_delivery URL directly, so the server remains the ZIP and path-safety authority."
  - "Keep the File System Access queue separate from standard attachment delivery."
  - "Record unavailable runtime evidence and human UAT as pending instead of inferring acceptance from static checks."
patterns-established:
  - "Selected-folder standard downloads are a single browser attachment, while enhanced downloads retain member-level progress and recovery."
requirements-completed: [DOWNLOAD-52, PLACEHOLDER-52]
duration: 24min
completed: 2026-11-27
---

# Phase 52 Plan 08: Browser Delivery and ZA Placeholder Summary

**Selected folder downloads now hand the browser one authorized path-preserving ZIP, while absent covers use stable ZA-blue glass data URIs without replacing real artwork.**

## Performance

- **Duration:** 24 min
- **Completed:** 2026-11-27
- **Tasks:** 2/2
- **Files modified:** 6

## Accomplishments

- Switched standard browser delivery from flattened member anchors to the generated manifest attachment endpoint.
- Made selected safe relative paths and selected size visible in the existing download dialog without calling partial selections complete.
- Replaced the common missing-cover backdrop with static, stable ZA blue-glass variants while retaining distinct identified and unmatched state marks.
- Documented scan, catalog, stale-match, manifest-delivery, and fallback ownership, and recorded precise pre-UAT evidence.

## Task Commits

1. **Task 1: Hand standard folder delivery to the authorized attachment endpoint** - `921637702` (feat)
2. **Task 2: Rework the shared fallback resolver and finalize honest pre-UAT evidence** - `2772e116c` (feat)

## Files Created/Modified

- `frontend/src/v2/composables/useBrowserDownloadQueue/index.ts` - Hands standard downloads to one generated attachment URL and leaves enhanced transfers unchanged.
- `frontend/src/v2/components/GameDetails/DownloadSelectionDialog.vue` - Displays selected safe relative paths and selected bytes.
- `frontend/src/v2/utils/covers.ts` - Generates static name-derived ZA glass cover fallbacks with separate state marks.
- `docs/FRONTEND_ARCHITECTURE.md` - Documents standard versus enhanced delivery and fallback ownership.
- `docs/BACKEND_ARCHITECTURE.md` - Documents serial, catalog, transition, and attachment ownership.
- `52-VALIDATION.md` - Records passing, partial, blocked, and pending evidence honestly.

## Decisions Made

- Standard mode uses the generated attachment endpoint and does not create client ZIPs, transfer sessions, or flattened member downloads.
- Enhanced mode remains the sole owner of File System Access member writes, progress, retry, and resume behavior.
- Placeholder output remains a data URI behind the existing absent-artwork resolver, so selected, provider, and uploaded covers retain precedence.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- `npm run typecheck` did not finish before the 30-second execution ceiling. It is recorded as incomplete, not passing.
- The isolated manifest ZIP receipt remains blocked by existing standalone backend configuration and package initialization limitations. No runtime resource or project configuration was changed.

## Verification

- PASS: `cd frontend && trunk check src/v2/composables/useBrowserDownloadQueue/index.ts src/v2/components/GameDetails/DownloadSelectionDialog.vue`
- PASS: `cd frontend && trunk check src/v2/utils/covers.ts src/v2/composables/useBrowserDownloadQueue/index.ts src/v2/components/GameDetails/DownloadSelectionDialog.vue`
- PASS: `cd frontend && npm run build`
- PASS: `trunk check docs/FRONTEND_ARCHITECTURE.md docs/BACKEND_ARCHITECTURE.md`
- PASS: `git diff --check`
- INCOMPLETE: `cd frontend && npm run typecheck` exceeded the execution ceiling without a completion result.
- NOT RUN: Tests and browser automation, as prohibited by the Phase 52 validation contract.

## Known Stubs

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Human UAT must verify Firefox nested-folder attachment delivery, both fallback states in dark and light themes, and mouse, touch, keyboard, and gamepad reachability.
- The normal isolated application harness still needs the nested ZIP receipt. Asynchronous physical owned cleanup remains pending and is not claimed complete.

## Self-Check: PASSED

- Confirmed all listed production files and `52-VALIDATION.md` exist.
- Confirmed task commits `921637702` and `2772e116c` exist in Git history.

*Phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire*
*Completed: 2026-11-27*
