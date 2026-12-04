---
phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner
plan: 04
subsystem: database-api
tags: [sqlalchemy, alembic, fastapi, owned-media, logo]
requires:
  - phase: 51-za-medien-bei-bestehender-zuordnung-nachladen-und-bewusste-l
    provides: Owned-media storage, suppression, content access, and versioned catalog mutations
provides:
  - Multiple owned logo candidates with one nullable active logo reference
  - Locked logo selection, clearing, and deletion fallback
  - Authorized raster-logo upload and detail projection
affects: [59-06-provider-media, 59-07-game-detail-header, post-uat-logo-regression]
tech-stack:
  added: []
  patterns: [nullable owned-media singleton pointer, locked role-scoped selection]
key-files:
  created:
    - backend/alembic/versions/0155_active_owned_logo_candidates.py
  modified:
    - backend/models/rom/_aggregate.py
    - backend/handler/database/roms_media_placements.py
    - backend/endpoints/roms/media.py
    - backend/endpoints/responses/rom_detail.py
key-decisions:
  - "Active logos use a nullable ROM foreign key rather than a placement surface."
  - "Logo uploads reuse the verified GIF, PNG, JPEG, and WebP owned-image pipeline."
  - "The active logo URL is a ROM-visible content route, never an owned storage path."
patterns-established:
  - "Singleton media choices validate owner, role, active state, and expected version under the ROM lock."
requirements-completed: [LOGO-59-01, LOGO-59-02, LOGO-59-03, MEDIA-59-02]
duration: 12min
completed: 2026-12-04
---

# Phase 59 Plan 04: Owned Logo Candidate and Active Selection Summary

**Owned raster logo candidates now use the existing media lifecycle, with an atomic zero-or-one active logo and a permission-checked detail content URL.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-04T14:14:00Z
- **Completed:** 2026-12-04T14:25:53Z
- **Tasks:** 3/3
- **Files modified:** 9

## Accomplishments

- Added the `logo` owned-media role, nullable active ROM reference, and a reversible cross-dialect-oriented Alembic migration.
- Added expected-version locked select-or-clear logic that accepts only active same-ROM logo candidates and clears the pointer before candidate deletion.
- Extended the authorized upload route with the existing bounded raster validation pipeline. SVG and arbitrary MIME formats remain rejected.
- Exposed the active logo ID and protected content URL in detailed ROM responses without adding a gallery placement or storage path.

## Task Commits

1. **Task 1: Add the portable logo role and nullable active relation** - `d539c2796` (`feat`)
2. **Task 2: Implement locked selection, clearing and deletion fallback** - `c0a4cb8b0` (`feat`)
3. **Task 3: Extend existing media upload and authorized logo mutation routes** - `b26b30339` (`feat`)

## Files Created/Modified

- `backend/alembic/versions/0155_active_owned_logo_candidates.py` - Adds the logo enum constraint value and nullable active-logo FK with downgrade support.
- `backend/models/rom/_shared.py` and `backend/models/rom/_aggregate.py` - Define the logo role and ORM relation.
- `backend/handler/database/roms_media.py` and `backend/handler/database/roms_media_placements.py` - Allow secure logo uploads and lock selection/deletion mutations.
- `backend/endpoints/roms/media.py` and `backend/endpoints/responses/rom_detail.py` - Add the protected API contract and detail projection.
- `docs/BACKEND_ARCHITECTURE.md` - Documents the active-logo responsibility in the ROM media mutation boundary.

## Decisions Made

- The active logo is a nullable FK, not an overview/background/screenshot placement, so no logo can be converted into a gallery surface.
- `media_id: null` explicitly clears the active logo. A non-null ID must be an active, same-ROM `logo` with owned content under the expected-version lock.
- Image ingestion reuses `store_owned_media_image`, retaining its 10 MiB cap, Pillow verification, server-generated path, raw MIME, and GIF/PNG/JPEG/WebP allowlist.

## Deviations from Plan

None - plan executed exactly as written after the plan ownership correction added the pre-existing upload allowlist owner.

## Issues Encountered

- `cd backend && uv run alembic heads` could not load the migration graph because the local environment does not define `ROMM_AUTH_SECRET_KEY`. No migration upgrade/downgrade was attempted, as runtime migration checks are prohibited before UAT.

## Verification

- `cd backend && trunk check models/rom/_shared.py models/rom/_aggregate.py models/rom/_owned_media.py alembic/versions/0155_active_owned_logo_candidates.py` passed. The migration is intentionally ignored by Trunk's mypy integration.
- `cd backend && trunk check handler/database/roms_media_placements.py endpoints/responses/rom_detail.py` passed.
- `cd backend && trunk check endpoints/roms/media.py handler/database/roms_media.py` passed.
- No tests, suites, provider requests, browser work, production/NAS access, deployment, or runtime migrations ran.

## Known Stubs

None.

## Next Phase Readiness

Plan 59-06 can add permitted provider logo reconciliation to the established owned-media lifecycle. Plan 59-07 can consume `active_owned_logo_media_id` and `active_owned_logo_content_url` in the game-detail header. Generated frontend contract output remains deferred to the planned final API generation wave.

## Self-Check: PASSED

- Migration file exists and all three task commits are present in the local history.

---
*Phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner*
*Completed: 2026-12-04*
