# Phase 84 technical verification

## Executed static gates

- `PYTHONPYCACHEPREFIX=$TMPDIR/... uv run python -m compileall models alembic/versions handler/database/roms_media_placements.py`, passed.
- `PYTHONPYCACHEPREFIX=$TMPDIR/... uv run python -m compileall handler/metadata/owned_media_initialization.py handler/database/roms_media_placements.py handler/scan_metadata_finalize.py endpoints/roms/manual_match.py endpoints/roms/mutations.py endpoints/sockets/scan_rom_identification.py`, passed.
- `PYTHONPYCACHEPREFIX=$TMPDIR/... uv run python -m compileall handler models endpoints`, passed.
- Scoped `trunk fmt` and `trunk check` on all changed backend, migration and architecture files, passed. The migration is intentionally ignored by Trunk mypy; no forced migration type check was required.

No test was added or executed. No browser, provider, NAS, database, Docker or deployment action occurred.

## Root UAT, new or changed

- On a newly confirmed identity with already cataloged suitable media, verify one Hero and Logo appear when available.
- Verify Overview selects at most five screenshots and never artwork.
- Verify Background selects at most five duplicate-free artwork/screenshot entries, using both categories when both exist.
- Verify scarcity leaves fewer entries without placeholders.
- Clear Hero, Logo, Screenshots and Backgrounds independently, then repeat scan, metadata refresh, provider change and mapping: each cleared role stays empty.
- Verify animated Hero retains animation and a transparent Logo remains fully visible.

## Root UAT, must remain unchanged

- Existing fallback behavior when no suitable media exists.
- Existing ten-per-category provider inventory limit, suppression and deletion behavior.
- Existing manual media choices, including ROM7077 corrections and learning evidence; ROM7078 remains only an open preview.

Browser verification is Root-owned. This report does not claim Live UAT acceptance.
