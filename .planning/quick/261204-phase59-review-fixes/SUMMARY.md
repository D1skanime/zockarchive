---
quick_id: 261204-phase59-review-fixes
title: Correct Phase 59 code-review blockers before human UAT
status: complete
completed: 2026-12-04
commits:
  - f79f3d07e
  - 9e0d6c75c
  - 8cc9fb612
  - b1f641f99
---

# Phase 59 review-fix summary

All four pre-UAT code-review findings are corrected without a parallel media,
upload, or scanner-selection pipeline.

## Changed behavior

- The owned-logo migration downgrade now clears active logo pointers and deletes
  logo candidates before it reinstates the pre-logo role constraint.
- Multiple logo files upload serially. Each next request carries the successful
  response's current ROM version, and the success message counts only uploaded
  candidates. A genuine external version conflict still follows the existing
  refresh-and-warning path.
- Media-only refresh keeps retained actual-origin inventories and supplements
  each configured missing origin before it persists the combined metadata once.
  This prevents retained IGDB inventory from suppressing SGDB artwork or logos.
- Platform responses expose the backend's canonical `selection_key`. The scanner
  store, selected values, retained selections, and media-only scope resolution
  consume that key, so legacy `pc` and canonical `win` do not become separate
  scan targets.

## Files changed

- `backend/alembic/versions/0155_active_owned_logo_candidates.py`
- `frontend/src/v2/components/GameDetails/useLogoMedia.ts`
- `backend/endpoints/sockets/scan_media.py`
- `backend/endpoints/responses/platform.py`
- `frontend/src/__generated__/models/PlatformSchema.ts`
- `frontend/src/__generated__/models/ScannablePlatformSchema.ts`
- `frontend/src/stores/platforms.ts`
- `frontend/src/v2/components/Scan/ScanViewContent.vue`
- `frontend/src/v2/components/shared/PlatformSelect.vue`
- `frontend/src/v2/composables/useScanView/index.ts`

## Verification

- Passed source compilation for the changed migration and backend modules.
- Passed scoped Trunk checks for `scan_media.py` and `platform.py`.
- Regenerated the OpenAPI TypeScript artifacts from a temporary local app schema
  export. No HTTP server, provider API, browser, or persistent runtime resource
  was started.
- Passed `npm run typecheck` and `npm run build` in `frontend/`.
- The build retained pre-existing CSS `:deep` and dependency `eval` warnings;
  it completed successfully and those files were outside this correction.
- No tests were added, altered, or run, and no full suite was started under the
  active pre-UAT policy.

## Commits

- `f79f3d07e` `fix(59): reversible logo migration`
- `9e0d6c75c` `fix(59): Logo-Uploads serialisieren`
- `8cc9fb612` `fix(59): Medien-Refresh nach Herkunft bündeln`
- `b1f641f99` `fix(59): Scanner-Auswahl kanonisieren`

## Remaining limits

- Supported-dialect upgrade/downgrade coverage and behavior tests remain for
  the post-UAT test phase, as required by the active test policy.
- Provider responses were not contacted. Human UAT must use the normal
  configured development flow and report an unavailable provider or empty
  catalog response as a provider boundary.
