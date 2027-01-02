---
phase: 96-za-katalogschutz-paket-2-spieleintr-ge-scan-quellen-und-inse
plan: "01"
subsystem: catalog
tags: [locking, source-identity, database]
requires: [phase-94, phase-95]
provides: [transactional-source-locks, insert-conflicts]
affects: [scan-publication, source-rebind]
tech-stack:
  added: []
  patterns: [transaction-owned-identity-fence, ordered-locks]
key-files:
  created: [backend/handler/database/catalog_source_fence.py, backend/handler/database/catalog_source_mutation.py, backend/alembic/versions/0205_catalog_source_locks.py, backend/models/catalog_source_lock.py]
  modified: [backend/handler/database/roms_core.py, backend/handler/database/rom_source_identity_handler.py, backend/handler/database/roms_query_results.py, backend/handler/database/catalog_platform_fence.py, backend/decorators/database.py, backend/handler/filesystem/owned_writer_domain.py, docs/BACKEND_ARCHITECTURE.md]
key-decisions:
  - Persistent hashed lock rows serialize absent and existing source identities in READ COMMITTED transactions.
  - Plain inserts use shared local and platform reservations; other writers remain exclusive.
  - Both catalog coverage guards remain closed.
completed: 2027-01-02
---

# Phase 96 Plan 01: Source identity fence summary

New ROM inserts and source rebinds coordinate on transaction-owned logical or physical identity rows, while independent plain inserts can proceed concurrently on the same platform.

## Changes

- Added a persistent source lock table, ordered identity digests, isolation checks, and transaction-end release. Source mutations lock old and proposed logical identities; physical persistence and rebind include descriptor identity.
- New inserts recheck the logical owner after locking. Only the named logical-source unique violation becomes `CatalogSourceConflict`; unrelated integrity errors propagate and the owning transaction must roll back.
- Added shared platform/root lock support and a shared local writer reservation for plain new ROMs with no loaded relationships. Exclusive writers retain their existing reservation; lock upgrades fail closed. Existing platform and root users stay exclusive unless explicitly opted in.
- Corrected PostgreSQL owner locks to target the ORM table rather than nullable outer joins. Documented the contract and retained lock-row growth in the backend architecture.

## Evidence

- The preflight in `96-PREFLIGHT.md` was already run at `f7bc14e11` and was not repeated as the prerequisite.
- `bash "$TMPDIR/za96-lock-run.sh"`: isolated PostgreSQL lock rows serialize the same identity, release on commit and rollback, and admit a different identity. The probe uses temporary synthetic data and cleans up its containers and network.
- `bash "$TMPDIR/za96-rebind-run.sh"`: actual `add_rom` competing absent-row insertion waits and reports a conflict after commit; a second insert succeeds after rollback; distinct plain inserts on the same platform overlap. Real physical identity persistence and rebind passed. Shared platform/root locks coexist while an exclusive writer waits; the shared local writer reservation excludes an exclusive writer and rejects an upgrade. Real PostgreSQL source uniqueness and unrelated NOT NULL errors were distinguished.
- `bash "$TMPDIR/za96-migration-run.sh"`: isolated PostgreSQL Alembic upgrade and downgrade passed.
- `bash "$TMPDIR/za96-classify-run.sh"`: synthetic MySQL duplicate-key messages distinguish the named source index from an unrelated index. This is not a MySQL server test.
- Python compileall passed for the changed backend modules. Trunk checked the committed files in the Git commit hook with no issues. `git diff --check` passed.

## Limitations and follow-up

- This is not complete quick-scan coverage. Scan execution-slot, operation, mapping and folder-scope locks remain exclusive; stale detached scan updates, retry, finalization, and the real scan/correction races are assigned to plans 02 and 03. The primitive-only independent-source check is not proof of scan parallelism.
- MySQL and MariaDB server behavior, lock waiting, migration and rollback remain unverified. No complete suite, browser, external service, NAS, shared catalog or new permanent test was used.
- Lock rows are retained and grow with distinct identities. Writers not participating in this contract remain outside its coverage. Neither guard was opened.
- `roms_core.py` and `roms_query_results.py` remain below 500 physical lines; source-specific behavior was extracted into focused modules instead of expanding those handlers substantially.

## Deviations from plan

- Added an explicit SQLAlchemy metadata table and Alembic registration so future schema autogeneration does not treat the new lock table as unmanaged.
- The source-owned PostgreSQL locking query required an `OF` target because existing eager outer joins cannot all be locked on PostgreSQL.

## Self-Check

- Implementation commit: `12c3fcc07`.
- The migration and source-fence files are present in that commit. Plan 02 must establish the remaining scan-side contract before phase completion.
