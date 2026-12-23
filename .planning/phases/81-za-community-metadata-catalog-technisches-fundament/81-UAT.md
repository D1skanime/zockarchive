# Phase 81 Root UAT

## Vorbereitung

Root owns the approved Portainer ki-run adapter for the existing ZA Dev stack.
Do not start a second application stack. The already prepared fictional fixture
is retained at `$TMPDIR/za-catalog-uat` (`path za-catalog-uat` in the keep
file). To regenerate it if needed, use:

```bash
PYTHONPATH=backend uv run python backend/tools/generate_metadata_catalog_fixture.py "$TMPDIR/za-catalog-uat"
```

## Neu/geändert

1. As an administrator, open the catalog generation status. Confirm that no
   active catalog leaves ordinary library display and game counts unchanged.
2. Stage the fictional package through the protected import flow as `local`.
   Before activation, open `/settings/metadata-sources` and confirm namespace
   `za.fixture`, the chosen source label, and local trust; then explicitly
   activate it. Its only identities are
   `11111111-1111-4111-8111-111111111111` and
   `22222222-2222-4222-8222-222222222222`.
3. Link exactly two existing games using matching existing identifiers. Confirm
   a private German description remains visible over the catalog text; confirm
   a game without a local description can show a catalog German text and its
   provenance/revision.
4. Try a same-title but different platform/edition and a conflicting identifier.
   Neither may link automatically. Rejecting a candidate must remain respected.
5. Update, abort, and roll back a fixture generation. Existing games, files,
   components, personal metadata and local links must remain present. Offline
   library browsing and scanning must continue without a catalog download.

## Nur umgestellt, muss aussehen wie vorher

- Existing metadata editor descriptions and clear/reset behavior on desktop and
  mobile. Capture main-vs-branch image pairs before accepting the phase.
- Game Details Overview text provenance and ordinary provider fallback on
  desktop and mobile. Capture main-vs-branch image pairs before accepting.

## Evidence boundary

No browser automation, test suite, external provider request, real metadata
publication, repository hosting, push, or main merge is part of this UAT.
Root Live-UAT remains pending; this document records a handoff, not a passed
acceptance result.
