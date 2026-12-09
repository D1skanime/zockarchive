---
phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen
plan: "01"
subsystem: api
tags: [fastapi, sqlalchemy, alembic, openapi, hero-media]
requires: []
provides:
  - "Durable nullable focus coordinates for each owned Hero medium"
  - "Version-locked ROMS_WRITE Hero focus mutation"
affects: [66-02, 66-03, generated-frontend-contract]
tech-stack:
  added: []
  patterns:
    - "Complete nullable coordinate pairs are validated at the request and handler boundary."
key-files:
  created:
    - backend/alembic/versions/0160_add_owned_media_focus.py
  modified:
    - backend/models/rom/_owned_media.py
    - backend/endpoints/responses/rom_media.py
    - backend/endpoints/roms/media.py
    - backend/handler/database/roms_media_placements.py
key-decisions:
  - "Focus is nullable metadata stored as one complete decimal percentage pair."
  - "The mutation targets any active same-ROM Hero, independently of the selected Hero."
patterns-established:
  - "Hero focus uses the existing locked owned-media mutation boundary and canonical detail response."
requirements-completed: []
duration: 12min
completed: 2026-12-09
---

# Phase 66 Plan 01: Durable Hero Focus Contract Summary

**Owned Hero media now persist a complete optional focus pair through a protected, version-locked API mutation, while generated frontend contract work awaits the required local OpenAPI source.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-09T11:03:00Z
- **Completed:** 2026-12-09T11:15:27Z
- **Tasks:** 1 completed, 1 contract-generation step deferred
- **Files modified:** 6 product files, 1 planning artifact

## Accomplishments

- Added nullable `Numeric(5, 2)` `focus_x` and `focus_y` columns through reversible migration `0160`.
- Exposed nullable coordinates in owned-media responses and rejected partial focus points at the protected request boundary.
- Added `PUT /roms/{id}/media/hero/focus`, scoped to `ROMS_WRITE`, using the existing optimistic ROM lock and canonical detailed-ROM response.
- Limited updates to active Hero media owned by the requested ROM, without requiring that medium to be the selected Hero.

## Task Commits

1. **Task 1: Add a complete nullable focal point to owned Hero persistence and the protected API** - `1b68ad6ec` (feat)
2. **Task 2: Regenerate and consume the backend-owned frontend contract** - no commit, deferred because the required local OpenAPI source was unavailable.

## Files Created/Modified

- `backend/alembic/versions/0160_add_owned_media_focus.py` - adds and removes only nullable focus metadata.
- `backend/models/rom/_owned_media.py` - maps focal percentages for each owned medium.
- `backend/endpoints/responses/rom_media.py` - serializes focus fields and validates whole focus pairs.
- `backend/endpoints/responses/rom.py` - exposes the focus request through the compatibility facade.
- `backend/endpoints/roms/media.py` - provides the protected versioned focus route.
- `backend/handler/database/roms_media_placements.py` - performs the locked same-ROM active-Hero mutation.

## Decisions Made

- Stored focal percentages as two nullable fixed-precision values. The request and handler reject a half-null pair, so renderers never combine one saved coordinate with one default.
- Kept Hero selection separate from focus updates. An editor can preconfigure any active Hero belonging to the ROM.
- Reserved the pair for a future detector without implementing automatic detection.

## Deviations from Plan

None - product persistence and API work followed the plan. The planned contract-generation fallback was applied exactly as specified.

## Issues Encountered

- `http://127.0.0.1:3344/openapi.json` refused the connection. The plan permits generation only from an already-running local API that exposes the new schema and route. No backend, Docker service, migration, or alternative external source was started.
- No repository OpenAPI snapshot or existing alternative generator input was available. Generated files were not hand-edited, and the typed `setOwnedHeroFocus` transport bridge was not added because importing a non-generated `OwnedHeroFocusRequest` would create an invalid client contract.

## Verification

- `git diff --check -- backend/models/rom/_owned_media.py backend/endpoints/responses/rom_media.py backend/endpoints/responses/rom_detail.py backend/endpoints/responses/rom.py backend/endpoints/roms/media.py backend/handler/database/roms_media_placements.py backend/alembic/versions` passed before the product commit.
- No tests, migration run, Docker operation, browser operation, provider request, typecheck, lint, or build was run, as required before UAT and by this plan's verification boundary.

## User Setup Required

None - no external service configuration was changed.

## Next Phase Readiness

- Plans 66-02 and 66-03 can rely on the backend request and persisted response fields after the frontend generated contract is synchronized from an already-running local API.
- Before the typed v2 bridge can be completed, the existing owner of the local development API must make `http://127.0.0.1:3344/openapi.json` available after this backend change. Then run `frontend/npm run generate` once and inspect the generated diff. Do not hand-edit generated contract files.

## Self-Check: PASSED

- Product commit `1b68ad6ec` exists and contains the six listed product files.
- The migration and all listed source files exist in the working tree.

---
*Phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen*
*Completed: 2026-12-09*
