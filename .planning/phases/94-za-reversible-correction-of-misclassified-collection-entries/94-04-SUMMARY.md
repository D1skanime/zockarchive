---
phase: 94-za-reversible-correction-of-misclassified-collection-entries
plan: "04"
subsystem: database
tags: [catalog, scan, concurrency]
requires: ["94-03"]
provides: ["partial transaction-owned writer participation"]
affects: ["94-05"]
tech-stack:
  added: []
  patterns: ["blocking single-owner ROM row lock"]
key-files:
  modified: ["backend/handler/database/catalog_rom_fence.py", "backend/handler/database/roms_mutations.py", "backend/handler/database/roms_query_indexes.py", "docs/BACKEND_ARCHITECTURE.md"]
key-decisions:
  - "Keep application session isolation and block correction when coverage is incomplete."
completed: 2026-12-31
---

# Phase 94 Plan 04: Partial ROM writer participation

The existing file and component scan reconciliation methods, ROM-user creation,
and new ROM files with an explicit owner now take a blocking parent row lock
before their dependent work. Locks persist to transaction end without changing
existing isolation. The correction coverage guard continues to reject activation.

## Execution and evidence

- `bdda84482` adds the single-owner writer helper and scan reconciliation locks.
- `7f6ff4610` adds the ROM-user creation lock and architecture documentation.
- `1671adaa8` adds the lock for new files with an explicit owner.
- The actual decorated `sync_rom_files` and `sync_rom_components` methods were
  called in isolated synthetic schemas against a held correction fence on
  PostgreSQL 16 and MariaDB 11.3.2. Writer lock timeout established contention;
  fresh calls succeeded after holder commit and rollback. PostgreSQL writer used
  REPEATABLE READ; MariaDB used READ COMMITTED. Children were empty.
- Actual decorated `add_rom_user` and `add_rom_file` were similarly exercised on
  MariaDB READ COMMITTED. These are isolated probes, not complete schema tests.
- `PYTHONPYCACHEPREFIX=/tmp/za-94-pycache .venv/bin/python -m compileall -q
  backend/handler backend/endpoints`, scoped Trunk checks and `git diff --check`
  passed. Temporary database containers were removed.

## Deviations from Plan

Coverage is partial. Existing file merges and reassignments, file updates,
sibling user changes, bulk and scan publication, lifecycle cross-lock ordering,
source identity recovery and other owner classes remain unsupported. In
particular, REPEATABLE READ transactions with earlier snapshots and nonempty
relationships were not proven. Existing locks on update, delete and lifecycle
paths are inventoried in 94-BOUNDARIES.md; only the earlier synthetic delete
probe was performed for those paths. The always-rejecting guard prohibits future
correction until every relevant reader, writer and concurrent operation is
covered. No correction or suppression was enabled.

## Self-Check: PASSED

The changed modules, architecture and boundary inventory exist. Commits listed
above exist in the job branch. Wave-level reporting and story count are owned by
the phase orchestrator.
