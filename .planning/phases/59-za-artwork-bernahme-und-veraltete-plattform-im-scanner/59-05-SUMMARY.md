---
phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner
plan: 05
subsystem: backend metadata and scan media
tags: [igdb, provider-media, owned-media, scan, reconciliation]
requires:
  - phase: 59-01
    provides: Additive provider-owned media lifecycle and suppression keys.
  - phase: 59-04
    provides: Phase-level provider-media contracts used by scan publication.
provides:
  - Role-preserving IGDB cover, screenshot, and artwork inventories with native IDs.
  - Normal and media-only scan reconciliation from persisted IGDB inventory.
affects: [provider-media-refresh, owned-media, phase-59-plan-08]
tech-stack:
  added: []
  patterns: [persist provider-native inventory before catalog reload, reconcile from retained inventory]
key-files:
  created:
    - .planning/phases/59-za-artwork-bernahme-und-veraltete-plattform-im-scanner/59-05-SUMMARY.md
  modified:
    - backend/handler/metadata/igdb_handler.py
    - backend/handler/metadata/rom_media.py
    - backend/endpoints/sockets/scan_rom_identification.py
    - backend/endpoints/sockets/scan_rom_identification_media.py
    - backend/endpoints/sockets/scan_media.py
key-decisions:
  - "Keep IGDB artwork separate from screenshots and retain provider-native image IDs."
  - "Publish normal scans only from the post-reload retained IGDB inventory."
patterns-established:
  - "Normal provider scan: persist a role-preserving snapshot before merge, then reconcile it additively after reload."
requirements-completed: [MEDIA-59-01, MEDIA-59-03, DOC-59-01]
duration: 26min
completed: 2026-12-04
---

# Phase 59 Plan 05: IGDB scan media inventory Summary

**Normal IGDB scans now retain native-ID cover, screenshot, and artwork inventories, then publish only additive, suppression-aware owned-media candidates after catalog reload.**

## Performance

- **Duration:** 26 min
- **Started:** 2026-12-04T14:08:00Z
- **Completed:** 2026-12-04T14:34:51Z
- **Tasks:** 2/2
- **Files modified:** 5

## Accomplishments

- IGDB artworks are no longer appended to the screenshot URL list.
- Normalized IGDB metadata stores explicit cover, screenshot, and artwork lists with provider-native IDs, including empty lists.
- Normal identification and media-only refresh preserve the inventory before raw provider data is lost and reconcile it through the existing scan batch, suppression, and owned-media lifecycle.
- Publication no longer selects a source by metadata ordering or legacy cover/screenshot presence.

## Task Commits

1. **Task 1: Preserve correct IGDB role inventories at normalization and persistence** - `c62766c82` (feat)
2. **Task 2: Reconcile retained inventories in both normal scan paths** - `889dd90ae` (feat)

## Files Created/Modified

- `backend/handler/metadata/igdb_handler.py` - normalizes role-specific IGDB inventory with native media IDs.
- `backend/handler/metadata/rom_media.py` - retains and reads explicit provider inventory without legacy fallback during normal publication.
- `backend/endpoints/sockets/scan_rom_identification.py` - persists the normalized IGDB snapshot before catalog merge.
- `backend/endpoints/sockets/scan_rom_identification_media.py` - reconciles only the retained IGDB inventory after reload.
- `backend/endpoints/sockets/scan_media.py` - persists artwork-only IGDB hydration and resolves concrete provider origin.

## Verification

- `cd backend && trunk check handler/metadata/igdb_handler.py handler/metadata/rom_media.py` passed with no new issues.
- `cd backend && trunk check handler/metadata/igdb_handler.py handler/metadata/rom_media.py endpoints/sockets/scan_rom_identification.py endpoints/sockets/scan_rom_identification_media.py endpoints/sockets/scan_media.py` passed with no new issues.
- No tests, provider calls, browser sessions, production access, NAS access, deployment, or runtime service were used, as required before UAT.

## Decisions Made

- Persist concrete IGDB image IDs in the existing metadata snapshot so suppression uses provider identity plus role, while old URL-derived identities remain compatible through the existing candidate fallback.
- Treat a retained empty IGDB snapshot as a valid non-destructive result. It performs no retirement and cannot replace user-owned media or active placements.
- Defer shared-contract architecture documentation to Plan 08, as directed by this plan.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None. The change uses the existing HTTPS validation, candidate keys, suppression records, scan batch, and locked reconciliation paths.

## Next Phase Readiness

- Plan 08 can document the settled role-preserving provider-media contract.
- UAT can exercise configured non-production IGDB responses, including artwork-only and repeated scans, without changing the implementation path.

## Self-Check: PASSED

- Found all five modified backend files and this summary.
- Found task commits `c62766c82` and `889dd90ae` in repository history.

*Phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner*
*Completed: 2026-12-04*
