---
phase: 94-za-reversible-correction-of-misclassified-collection-entries
plan: "03"
subsystem: database
tags: [catalog, concurrency, transaction]
requires: ["94-02"]
provides: ["dormant ROM transaction fence"]
affects: ["94-04", "94-05"]
tech-stack:
  added: []
  patterns: ["ordered parent row locks", "fail-closed coverage"]
key-files:
  created: ["backend/handler/database/catalog_rom_fence.py"]
  modified: ["docs/BACKEND_ARCHITECTURE.md", ".planning/phases/94-za-reversible-correction-of-misclassified-collection-entries/94-BOUNDARIES.md"]
key-decisions:
  - "READ COMMITTED and NOWAIT only; correction activation remains blocked."
  - "Resolve and recheck direct owners; indirect ownership remains unsupported."
completed: 2026-12-31
---

# Phase 94 Plan 03: Catalog transaction fence

The dormant fence locks existing ROM rows in sorted order until transaction end and rejects correction until complete writer coverage exists. Direct relationship ownership can be rechecked after locking; indirect chains remain explicitly unsupported.

## Execution and evidence

- Commit `c7d4ef14d` implements the fence, boundary inventory, and architecture contract.
- Temporary isolated two-session SQLAlchemy probes invoked the actual module against synthetic ROM and relation tables. PostgreSQL 16.15 and MariaDB 11.3.2 at READ COMMITTED passed sorted owners, NOWAIT contention, release after commit and rollback, and current scalar evidence after a prior read. Both rejected REPEATABLE READ. The probe was run using `.venv/bin/python /tmp/za-94-fence-probe.py`; its model substitutes a small synthetic ROM table, not application ORM hydration.
- MySQL was unavailable locally. Version gates are syntax constraints, not proof that all admitted server versions work. No application writers, indirect chains, per-table evidence, or whole-transaction retry were verified.
- `PYTHONPYCACHEPREFIX=/tmp/za-94-pycache .venv/bin/python -m compileall -q backend/handler backend/models`, `git diff --check`, and scoped `trunk check` passed. The first compile attempt hit unwritable existing bytecode caches; an isolated cache resolved it.
- No new permanent tests, browser, real catalog, NAS, or deployment were used. Existing application writers are not fenced by this plan. READ COMMITTED restrictions cannot be added unconditionally to existing writers without checking compatibility.

## Deviations from Plan

Indirect owner resolution and MySQL concurrency evidence are explicitly unsupported instead of claimed complete. The correction coverage guard always rejects activation. NOWAIT provides a zero-wait lock policy; callers must roll back on every failure, with bounded retries restarting the complete transaction.

## Self-Check: PASSED

The module, architecture and boundary files exist; commit `c7d4ef14d` exists.
