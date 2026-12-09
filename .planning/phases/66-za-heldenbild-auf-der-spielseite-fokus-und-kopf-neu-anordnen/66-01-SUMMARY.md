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

**Owned Hero media persist a complete optional focus pair through a protected, version-locked API mutation, with the generated frontend contract and typed v2 transport synchronized from a local OpenAPI export.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-09T11:03:00Z
- **Completed:** 2026-12-09T11:15:27Z
- **Tasks:** 2 completed
- **Files modified:** 10 product files, 1 planning artifact

## Accomplishments

- Added nullable `Numeric(5, 2)` `focus_x` and `focus_y` columns through reversible migration `0160`.
- Exposed nullable coordinates in owned-media responses and rejected partial focus points at the protected request boundary.
- Added `PUT /roms/{id}/media/hero/focus`, scoped to `ROMS_WRITE`, using the existing optimistic ROM lock and canonical detailed-ROM response.
- Limited updates to active Hero media owned by the requested ROM, without requiring that medium to be the selected Hero.
- Exported the current FastAPI OpenAPI schema without starting a service, then regenerated and adopted the Hero-focus type diffs mechanically.
- Added the typed `setOwnedHeroFocus` v2 transport bridge using the generated nullable coordinate-pair request.

## Task Commits

1. **Task 1: Add a complete nullable focal point to owned Hero persistence and the protected API** - `1b68ad6ec` (feat)
2. **Task 2: Regenerate and consume the backend-owned frontend contract** - completed by the contract synchronization commit.

## Files Created/Modified

- `backend/alembic/versions/0160_add_owned_media_focus.py` - adds and removes only nullable focus metadata.
- `backend/models/rom/_owned_media.py` - maps focal percentages for each owned medium.
- `backend/endpoints/responses/rom_media.py` - serializes focus fields and validates whole focus pairs.
- `backend/endpoints/responses/rom.py` - exposes the focus request through the compatibility facade.
- `backend/endpoints/roms/media.py` - provides the protected versioned focus route.
- `backend/handler/database/roms_media_placements.py` - performs the locked same-ROM active-Hero mutation.
- `frontend/src/__generated__/models/OwnedHeroFocusRequest.ts` - generated request type for one complete nullable focus pair.
- `frontend/src/__generated__/models/RomOwnedMediaSchema.ts` - generated serialized focus coordinates.
- `frontend/src/__generated__/index.ts` - generated Hero-focus request export.
- `frontend/src/v2/data/adapters/legacy/services/api/rom.ts` - typed focus mutation transport.

## Decisions Made

- Stored focal percentages as two nullable fixed-precision values. The request and handler reject a half-null pair, so renderers never combine one saved coordinate with one default.
- Kept Hero selection separate from focus updates. An editor can preconfigure any active Hero belonging to the ROM.
- Reserved the pair for a future detector without implementing automatic detection.

## Deviations from Plan

None - product persistence and API work followed the plan. Contract synchronization used a temporary, service-free local OpenAPI export because the development API was not running.

## Issues Encountered

- The development API was not running, so its loopback OpenAPI endpoint could not be used. A temporary environment with a throwaway auth key and temporary configuration path allowed importing `backend/main.py` and calling `app.openapi()` without a server, Docker, migration, database, or external request. No environment values were recorded.
- The full generated output also contained a pre-existing, unrelated `ScanStats` drift. It was intentionally excluded from this focused Plan 66-01 synchronization.

## Verification

- `git diff --check -- backend/models/rom/_owned_media.py backend/endpoints/responses/rom_media.py backend/endpoints/responses/rom_detail.py backend/endpoints/responses/rom.py backend/endpoints/roms/media.py backend/handler/database/roms_media_placements.py backend/alembic/versions` passed before the product commit.
- The temporary OpenAPI export and `openapi-typescript-codegen` invocation succeeded, and the adopted generated diffs match its `OwnedHeroFocusRequest`, index export, and `RomOwnedMediaSchema` output.
- `git diff --check` passes for the synchronized generated files, typed transport, and this summary.
- No tests, migration run, Docker operation, browser operation, provider request, typecheck, lint, or build was run, as required before UAT and by this plan's verification boundary.

## User Setup Required

None - no external service configuration was changed.

## Next Phase Readiness

- Plans 66-02 and 66-03 can rely on the backend request, persisted response fields, generated TypeScript contract, and typed v2 transport.

## Self-Check: PASSED

- Product commit `1b68ad6ec` exists and contains the six backend product files.
- The generated Hero-focus contract and typed transport are included in the contract synchronization commit.

---
*Phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen*
*Completed: 2026-12-09*
