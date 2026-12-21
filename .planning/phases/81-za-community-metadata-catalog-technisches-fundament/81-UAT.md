# Phase 81 Root UAT

## Vorbereitung

Use the approved Portainer ki-run adapter for the existing ZA Dev stack. Do not
start a second application stack. Generate only fictional fixture data into a
reported `$TMPDIR` directory:

```bash
PYTHONPATH=backend uv run python backend/tools/generate_metadata_catalog_fixture.py "$TMPDIR/za-catalog-uat"
```

## Neu/geändert

1. As an administrator, open the catalog generation status. Confirm that no
   active catalog leaves ordinary library display and game counts unchanged.
2. Stage the fictional package through the protected import flow once it is
   enabled, review that it remains local trust, and explicitly activate it.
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
