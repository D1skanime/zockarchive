---
phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner
plan: 06
subsystem: backend-provider-media
tags: [steamgriddb, owned-media, provenance, scanner]
requires:
  - phase: 59-04
    provides: owned logo role and explicit active-logo selection
  - phase: 59-05
    provides: role-preserving IGDB provider inventory
provides:
  - Typed SteamGridDB grid, hero, and logo candidate normalization
  - Per-origin retained provider inventory shared by scan and refresh publishers
affects: [owned-media, scan-publication, manual-media-refresh]
tech-stack:
  added: []
  patterns: [provider-native-id-plus-role, actual-origin-inventory]
key-files:
  modified:
    - backend/adapters/services/steamgriddb.py
    - backend/handler/metadata/sgdb_handler.py
    - backend/handler/metadata/rom_media.py
    - backend/endpoints/sockets/scan_rom_identification_media.py
    - backend/endpoints/sockets/scan_media.py
    - docs/BACKEND_ARCHITECTURE.md
key-decisions:
  - "SteamGridDB heroes normalize as artwork and logos remain unselected logo candidates."
  - "Persisted provider inventories are reconciled by actual origin, never metadata source order."
---

# Phase 59 Plan 06: Provider-origin media inventory Summary

**SteamGridDB grids, heroes, and logos now enter the established owned-media lifecycle through typed, lock-filtered, provider-native inventories without changing an operator's active selections.**

## Accomplishments

- Added paginated documented SteamGridDB hero and logo access alongside grids.
- Retained native IDs, URLs, author, MIME, and dimensions in the persisted SGDB role inventory; locked entries are excluded before publication.
- Added the provider-only `logo` reconciliation role. It adds candidates only and cannot select an active logo.
- Replaced single-source media publication with explicit inventories per actual provider origin for normal scans, media-only scans, and explicit media refreshes.
- Kept legacy IGDB URL inventory readable while provider-qualified refreshes preserve native-ID plus role suppression identity.
- Documented frontend-visible provider provenance fields and the role matrix in backend architecture documentation.

## Task Commits

1. `925df90fd` `feat(59-06): SGDB-Heroes und Logos übernehmen`
2. `3ee8786a2` `feat(59-06): Provider-Inventare je Ursprung abgleichen`

## Verification

- `trunk check` passed for all modified Plan 06 backend and architecture files.
- `git diff --check` passed.
- No tests, complete suites, provider API calls, browser sessions, production/NAS access, deployment, migrations, or runtime services ran before UAT.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical functionality] Allowed provider logo candidates in the existing lifecycle owner**

- **Found during:** Task 1
- **Issue:** `reconcile_provider_owned_media` rejected the already-defined `logo` role, preventing SGDB logo candidates from persisting.
- **Fix:** Added only `RomOwnedMediaRole.LOGO` to the provider reconciliation allowlist. Direct-upload ownership remains with Plan 04.
- **Files modified:** `backend/handler/database/roms_media.py`
- **Commit:** `925df90fd`

## Known Stubs

None. Empty, failed, or unavailable provider inventories are retained as non-destructive no-op inventories.

## Threat Flags

None. The implementation uses existing authenticated provider access, lock filtering, HTTPS candidate validation, bounded media storage, provider-native suppression identity, and locked reconciliation.

## Self-Check: PASSED

- All Plan 06 implementation files and this summary exist.
- Both task commits exist in Git history.
