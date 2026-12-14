---
phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede
plan: "01"
subsystem: downloads
tags: [fastapi, sqlalchemy, alembic, vue, pinia, openapi]
requires:
  - phase: 74-za-downloads-ohne-erneute-vollpr-fung-unver-nderte-originald
    provides: Reusable but unaccepted predecessor implementation
provides:
  - Durable source-version and block-evidence foundation
  - Immutable manifest plans and protected order projection
  - AppLayout-owned v2 order lifecycle and documented provenance
affects: [standard-download-http, download-status-ui, root-uat]
tech-stack:
  added: [idb]
  patterns: [immutable source evidence, user-scoped order projection, bounded verified delivery]
key-files:
  created:
    - backend/models/download_source_version.py
    - backend/models/download_manifest_order.py
    - backend/handler/database/download_manifest_creation.py
    - frontend/src/v2/composables/useDownloadOrderLifecycle/index.ts
    - .planning/phases/75-za-standarddownload-unver-nderter-originaldateien-http-wiede/75-DELTA.md
  modified:
    - backend/endpoints/download_manifests.py
    - backend/handler/download_manifest_delivery.py
    - frontend/src/v2/stores/downloadOrders.ts
    - frontend/src/v2/layouts/AppLayout.vue
    - docs/BACKEND_ARCHITECTURE.md
key-decisions:
  - "The predecessor branch is a code source only and does not supply Phase 75 UAT acceptance."
  - "Enhanced browser storage remains compatibility-only and requires renewed authorization where applicable."
  - "Current GSD metadata and router ownership take precedence over historical non-download refactors."
patterns-established:
  - "Source evidence is prepared once, version-bound and reused for guarded delivery."
  - "AppLayout owns one authenticated order-store hydration and reconnect lifecycle."
requirements-completed: [ZA-DL-01, ZA-DL-02, ZA-DL-03]
duration: 58min
completed: 2026-12-14
---

# Phase 75 Plan 01: Adopted source evidence and durable download orders Summary

**Version-bound source evidence, immutable manifest plans and user-scoped order projections were adopted by documented cherry-pick without representing the predecessor's unfinished UAT as accepted.**

## Accomplishments

- Cherry-picked the smallest connected source-evidence, delivery, order and v2 lifecycle sequence from `ki/za-261214-59ea`.
- Added `75-DELTA.md` with the inspected predecessor commit, timestamp, selected dependencies, conflict resolutions and UAT boundary.
- Retained enhanced browser code only as dormant compatibility behavior while preserving standard native-handoff and order-projection foundations.
- Merged immutable-order and v2 lifecycle ownership into the current architecture documentation.

## Task Commits

1. **Task 1: Inventory and adopt foundations** - `d959c002d` through `acff45cad` (documented cherry-pick sequence)
2. **Task 2: Restore v2 contract and lifecycle** - `abe7ada3b`, `99f8ebc0d`, `cf40f976a`, `acff45cad` (adopted API, store, lifecycle and projection commits)
3. **Generated-contract formatting** - `290c21f04`
4. **Verified transfer result typing** - `47ddac433`

## Files Created/Modified

- `backend/models/download_source_version.py` - Immutable source-version and block-evidence ownership.
- `backend/models/download_manifest_order.py` - User-scoped durable order, entry and attempt state.
- `backend/handler/database/download_manifest_creation.py` - Focused manifest creation and evidence preparation coordination.
- `backend/handler/download_manifest_delivery.py` - Bounded verified delivery integration.
- `frontend/src/v2/stores/downloadOrders.ts` - Canonical persisted order projection.
- `frontend/src/v2/composables/useDownloadOrderLifecycle/index.ts` - Single authenticated hydration and reconnect lifecycle.
- `docs/BACKEND_ARCHITECTURE.md` and `docs/FRONTEND_ARCHITECTURE.md` - Current ownership and browser-boundary documentation.
- `75-DELTA.md` - Adoption provenance and unaccepted-UAT record.

## Decisions Made

- Excluded historical Phase 74 planning, UAT, fixture and test artifacts from the adoption.
- Preserved current router and GSD metadata ownership while retaining the download-specific module decomposition.
- Did not change existing test fixtures before Root UAT, even though generated contract additions expose their known type drift.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Type correctness] Corrected the verified transfer result lease type.**
- **Found during:** Task 2 verification.
- **Issue:** The result exposed a verified lease but declared the unrelated direct lease type, causing a new mypy error.
- **Fix:** Declared `VerifiedDownloadManifestTransferLease` as the result type and removed its unused import.
- **Files modified:** `backend/handler/filesystem/download_manifest_transfer.py`
- **Verification:** Focused `py_compile` and Trunk check passed.
- **Committed in:** `47ddac433`

**Total deviations:** 1 auto-fixed correctness issue.

## Issues Encountered

- Initial cherry-pick was blocked by uncommitted Phase 75 GSD metadata. The coordinator committed that metadata as `5a6adebdb`; adoption then proceeded without stashing or discarding it.
- Historical router and planning conflicts were resolved by retaining current ownership and omitting unrelated predecessor artifacts.
- The repository-owned offline OpenAPI exporter was attempted without services. It cannot create the schema in this checkout because its application import requires an unavailable writable `/app/romm/config` path. No secret, service or runtime data was used. The adopted generated contract remains the predecessor's checked-in contract.
- `npm run typecheck` remains red only in existing scan and download test fixture source because the adopted generated schema adds required fields. Per the pre-UAT rule, no tests or test fixtures were changed. The production build passes.

## Verification

- Passed: focused backend `py_compile` with temporary bytecode storage.
- Passed: scoped Trunk check after the transfer-result correction.
- Passed: `git diff --check`.
- Passed: `npm run build`.
- Not run: tests, test suites, browser automation, Docker, NAS or external services.
- Not passed: `npm run typecheck`, limited to pre-UAT test-fixture schema drift described above.

## Known Stubs

None. The adopted enhanced mode is deliberately retained compatibility code, not a stub or a completed Phase 75 standard mode.

## Next Phase Readiness

The branch now supplies durable source evidence, manifest plan, guarded delivery and authenticated order-lifecycle primitives for the standard HTTP contract and truthful UI plans. Native browser resume, mobile layout, real browser behavior, synthetic UAT and Root acceptance remain open and must not be inferred from this adoption.

## Self-Check: PASSED

The delta and summary files exist, and the documented adoption, formatting and
type-correction commits are present in the branch history.

*Phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede*
*Completed: 2026-12-14*
