---
phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner
plan: 03
subsystem: frontend
tags: [vue, pinia, openapi, scanner, platform-mapping]
requires:
  - phase: 59-02
    provides: Authoritative mapping-aware scanner platform projection at `/api/platforms/scannable`
provides:
  - Scanner-only Pinia cache backed by the authoritative projection
  - Race-safe invalidation after storage mapping mutations and on Scan entry
  - Filesystem-only discovery without extending scanner authority to catalog rows
affects: [scan-ui, storage-mappings, platform-cache]
tech-stack:
  added: []
  patterns:
    - Force-refresh scanner projections with a request sequence so stale responses cannot overwrite current state
    - Keep the historical platform catalog separate from scanner eligibility
key-files:
  created:
    - frontend/src/__generated__/models/ScannablePlatformSchema.ts
  modified:
    - frontend/src/stores/platforms.ts
    - frontend/src/v2/composables/useScanView/index.ts
    - frontend/src/v2/views/Storage/PlatformStorageMapping.vue
    - frontend/src/__generated__/index.ts
key-decisions:
  - "Scanner choices consume the backend projection, while allPlatforms remains the unfiltered catalog."
  - "A selected platform is removed only after a successful refreshed projection proves it invalid."
patterns-established:
  - "Scanner cache refresh: invalidate the projection before a mapping mutation refresh and ignore superseded responses."
requirements-completed: [SCAN-59-01]
duration: 17min
completed: 2026-12-04
---

# Phase 59 Plan 03: Scanner Projection Cache Summary

**Authoritative scanner platform choices now refresh after mapping changes, preserving valid zero-ROM CPS3 mappings while excluding stale catalog-only rows.**

## Performance

- **Duration:** 17 min
- **Started:** 2026-12-04T14:17:00Z
- **Completed:** 2026-12-04T14:33:57Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments

- Regenerated the backend-owned TypeScript contract, including `ScannablePlatformSchema`.
- Added a distinct, race-safe scanner projection cache without changing the catalog cache used by non-scanner views.
- Refresh scanner candidates after mapping saves, mapping removals, and Scan view entry. Existing selections survive unless the fresh projection rejects them.

## Task Commits

1. **Task 1: Regenerate the backend-owned platform contract and implement the scanner projection cache** - `ede11542b` (feat)
2. **Task 2: Refresh scanner options at the mapping and scan-view boundaries** - `9710a2718` (feat)

## Files Created/Modified

- `frontend/src/stores/platforms.ts` - separates scanner projection state from the historical catalog and prevents stale request responses from winning.
- `frontend/src/v2/composables/useScanView/index.ts` - force-refreshes authoritative candidates and retains only selections confirmed by the refreshed projection.
- `frontend/src/v2/views/Storage/PlatformStorageMapping.vue` - refreshes the scanner projection after successful mapping settlement.
- `frontend/src/__generated__/models/ScannablePlatformSchema.ts` - generated typed contract for the scanner-specific route.
- `frontend/src/__generated__/index.ts` - exports the generated scanner model and current generated API additions.

## Decisions Made

- The client does not infer scan eligibility or special-case CPS3. The backend projection is authoritative, so zero-ROM mapped CPS3 remains valid by the same generic rule as every platform.
- Filesystem discovery is included only where its row has no catalog counterpart. A catalog row must come from the scanner projection, never from the historical catalog merge.
- No frontend architecture documentation update was required because this changes an existing store's internal cache source and retains its public catalog role.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Exported the local OpenAPI contract without a running development server**
- **Found during:** Task 1
- **Issue:** The configured generator input at `127.0.0.1:3344/openapi.json` was unavailable.
- **Fix:** Generated the OpenAPI document from the local backend application with a temporary local runtime path and non-persistent placeholder secret, then ran the installed generator against that document.
- **Files modified:** `frontend/src/__generated__/index.ts`, generated model files
- **Verification:** The generated `ScannablePlatformSchema` includes `/api/platforms/scannable`; frontend typecheck and production build passed.
- **Committed in:** `ede11542b` (part of Task 1)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** The generated output remains sourced from the local backend contract. No package, provider, browser, production, or persistent runtime resource was used.

## Issues Encountered

- The production build reports existing CSS `:deep` syntax and dependency `eval` warnings, but completed successfully. These warnings are outside this plan's files and were not changed.

## Known Stubs

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Scan now consumes the server's eligibility projection on each entry and after mapping changes.
- Human UAT can verify a corrected stale platform disappears after refresh while a mapped zero-ROM CPS3 remains selectable.

## Self-Check: PASSED

- Confirmed the summary and all three modified handwritten frontend files exist.
- Confirmed task commits `ede11542b` and `9710a2718` exist in the repository history.
