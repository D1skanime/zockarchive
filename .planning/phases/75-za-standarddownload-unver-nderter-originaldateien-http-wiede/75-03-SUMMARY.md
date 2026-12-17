---
phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede
plan: "03"
subsystem: downloads
tags: [vue, pinia, native-browser-download, responsive-ui, i18n]
requires:
  - phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede
    plan: "02"
    provides: Stable version-bound original-file delivery URLs
provides:
  - Truthful persisted projection of native browser handoffs
  - Per-original-file retry without browser pause or cancellation claims
  - Responsive original-file status rows for the global and game views
affects: [root-uat, native-browser-downloads, download-status-ui]
tech-stack:
  added: []
  patterns: [browser-boundary projection, per-file native retry, xs status wrapping]
key-files:
  created: []
  modified:
    - frontend/src/v2/composables/useBrowserDownloadQueue/index.ts
    - frontend/src/v2/components/Downloads/DownloadOverview.vue
    - frontend/src/v2/components/GameDetails/DownloadManager.vue
    - frontend/src/v2/components/GameDetails/PcComponents.vue
    - docs/FRONTEND_ARCHITECTURE.md
    - docs/DOWNLOAD_OPERATIONS.md
key-decisions:
  - "Standard handoff accepts only original-file plan entries and closes its claim as a retryable unknown browser outcome."
  - "The active standard flow offers no enhanced-mode selection, local completion, pause or cancellation control."
  - "Both the game and global view use the same durable order projection."
patterns-established:
  - "Native browser outcome: distinguish server handoff or observed delivery from unobservable local persistence and completion."
  - "Mobile order rows use token spacing, min-width zero, overflow wrapping and the existing html breakpoint attributes."
requirements-completed: [ZA-DL-07, ZA-DL-08, ZA-DL-09]
metrics:
  duration: 75min
  completed: 2026-12-14
---

# Phase 75 Plan 03: Ehrliche Standarddownload-UI Summary

**Die v2-Standardansicht übergibt nur unveränderte Originaldateien an den Browser und zeigt anschließend ausschließlich belegbare Server- und Übergabefakten.**

## Accomplishments

- Filtered the active native queue to immutable original-file entries, excluding digest blocks and raw transfer parts.
- Replaced misleading aggregate progress, reconstruction text, pause and cancellation controls with one responsive original-file row and a targeted retry action.
- Removed the enhanced-mode choice from the active start dialog. Persisted enhanced records remain visible only as dormant records that need their prior folder permission again.
- Updated all 18 locale catalogs, the v2 architecture description and the German download operations guide for original-file delivery and browser limits.

## Task Commits

1. **Task 1 and 2: Native handoff, truthful projection and responsive copy** - `95b85e289` (feat)

## Files Created/Modified

- `frontend/src/v2/composables/useBrowserDownloadQueue/index.ts` - Claims and releases a native handoff as a retryable unknown browser outcome.
- `frontend/src/v2/composables/useBrowserDownloadQueue/nativeHandoff.ts` - Restricts native handoff to complete original-file entries.
- `frontend/src/v2/components/Downloads/DownloadOverview.vue` - Provides the shared persisted order projection with per-file retry and xs wrapping.
- `frontend/src/v2/components/GameDetails/DownloadManager.vue` - Reuses the same order projection in game details.
- `frontend/src/v2/components/GameDetails/DownloadSelectionDialog.vue` and `PcComponents.vue` - Start only the standard native flow.
- `docs/FRONTEND_ARCHITECTURE.md` and `docs/DOWNLOAD_OPERATIONS.md` - Describe ownership, browser-permission recovery and directory limits.

## Decisions Made

- A native handoff is retained as an explicit unknown browser outcome, not a local completion, durable byte count or verification result.
- Browser multi-download handling remains a per-file retry action because ZA cannot know whether the browser accepted an automatic follow-up handoff.
- Legacy enhanced entries are compatibility records, not an advertised alternative or an expanded workflow.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Correctness] Removed active enhanced controls from the start and game projection.**
- **Found during:** Task 1 and Task 2.
- **Issue:** The existing selector and transfer-history projection still offered enhanced mode plus browser pause and cancellation wording in the ordinary download path.
- **Fix:** Restricted the dialog and entry point to standard native delivery and replaced the game projection with the shared order projection. Retained enhanced records show only a dormant renewal-needed label.
- **Files modified:** `DownloadModeSelector.vue`, `DownloadSelectionDialog.vue`, `PcComponents.vue`, `DownloadManager.vue`, `DownloadOverview.vue`.
- **Verification:** Production build and focused Trunk check passed.
- **Committed in:** `95b85e289`

**Total deviations:** 1 correctness adjustment required to preserve the frozen enhanced-mode boundary.

## Issues Encountered

- `npm run typecheck` remains blocked by the known pre-UAT generated-schema drift in scan and download test fixtures. No tests or fixtures were changed, as required before Root UAT. The modified production components do not add a typecheck failure.

## Verification

- Passed: `npm run build`.
- Passed: locale parity and sorted-locale checks.
- Passed: focused Trunk check and `git diff --check`.
- Not passed: `npm run typecheck`, limited to the known test-fixture and scan-schema drift described above.
- Not run: tests, test suites, browser automation, browser inspection, Docker, providers or external services.

## Known Stubs

None. Browser-local completion, checksum verification, pause and cancellation are intentionally outside ZA observability and are communicated as such.

## Next Phase Readiness

The standard UI is ready for the isolated Root UAT setup in Plan 75-04. Root should verify browser acceptance, resume behavior and 390px layout in real Firefox and Chromium; this plan did not start a browser or prepare UAT resources.

## Self-Check: PASSED

The task commit exists and all listed code, documentation and locale files are present.

*Phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede*
*Completed: 2026-12-14*
