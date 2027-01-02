---
phase: quick-270102-8bk
plan: 01
status: complete
completed: 2027-01-02
---
# Retry checkpoint review corrections

`record_checked_game` records a pending retry for the same ROM by default, including skipped game results. Explicit caller decisions remain honored. Recovery continues to reject a different owner or incarnation.

`snapshot_entry_for_path` runs `snapshot_entries`, which calls `inspect_folder_conflicts` against the current catalog. Its `inventory_existing_rom_id` is current, rather than an immutable pre-scan value. The comparison is retained to fail closed.

## Verification

- `PYTHONPYCACHEPREFIX="$TMPDIR/za96-pycache" .venv/bin/python "$TMPDIR/za96-new-retry-run.py"`: passed in isolated MariaDB/Redis with a real RQ worker. Starting without a ROM row, it created the game and its pending checkpoint, confirmed a fresh inventory lookup returned the inserted ROM ID, interrupted before retry, and restarted a second real worker to publish a fixed fake provider description. There was no checkpoint or candidate manipulation.
- `PYTHONPYCACHEPREFIX="$TMPDIR/za96-pycache" .venv/bin/python "$TMPDIR/za96-skipped-retry-run.py"`: passed in isolated MariaDB. It invoked the real skipped-result checkpoint with a simulated coordinator containing pending work and checked the durable marker, ROM ID and incarnation.
- The first new-ROM fixture had no provider ID and therefore correctly had no retry candidate. A second attempt reached a provider method blocked by the harness; the fake lookup was added before the successful run. External DNS and provider requests remained blocked.
- Python compileall and targeted Trunk checked the changed module and architecture. No permanent tests, full suite, browser, shared catalog or NAS were used. Temporary scripts and resources are job-local.

## Documentation

The backend architecture now states that skipped results retain pending retry markers and recovery resolves the current catalog owner before accepting an inserted game.
