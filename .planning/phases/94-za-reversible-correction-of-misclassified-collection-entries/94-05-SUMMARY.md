---
phase: 94-za-reversible-correction-of-misclassified-collection-entries
plan: "05"
subsystem: database
tags: [catalog, notes, concurrency]
requires: ["94-04"]
provides: ["partial note writer participation"]
affects: ["94-06"]
tech-stack:
  added: []
  patterns: ["transaction-owned parent lock"]
key-files:
  modified: ["backend/handler/database/roms_files_sync.py", "docs/BACKEND_ARCHITECTURE.md", ".planning/phases/94-za-reversible-correction-of-misclassified-collection-entries/94-BOUNDARIES.md"]
key-decisions:
  - "Keep correction blocked while relationship writers lack proven coverage."
completed: 2026-12-31
---

# Phase 94 Plan 05: Partial relationship writer participation

ROM note creation, content-only update and owner-filtered deletion now acquire the existing blocking
parent ROM lock for the lifetime of their transaction. Commit `40a74bb6e`
and `9ded40b96` contain the implementation and boundary documentation.

## Evidence

An isolated MariaDB 11.3.2 READ COMMITTED probe invoked the actual decorated
`create_rom_note`, content-only `update_rom_note` and `delete_rom_note` methods against a held correction fence.
Each timed out and subsequently succeeded after both holder commit and rollback.
The schema contained synthetic ROM and note tables, not the full application
schema. The temporary container was removed. `compileall` for backend handlers
and endpoints, scoped Trunk, and `git diff --check` passed. No permanent tests,
browser, external service, real catalog or NAS were used.

## Deviations from Plan

Coverage remains partial. Note updates outside the content-only field set accept arbitrary fields,
including a possible owner change. Collection-wide membership, RomUser sibling updates,
existing file merge and deletion, TrackMeta alternate writers, bulk operations,
indirect cascades and stable multi-owner locking remain unsupported. PostgreSQL,
MySQL, prior snapshots and complete application schemas were not tested for
these note methods. The correction guard remains closed; this plan does not
establish safe correction or claim coverage of the remaining entry points.

## Self-Check: PASSED

The implementation, boundary inventory and architecture document exist, and
commit `40a74bb6e` is present. Wave reporting and Storybook counting are owned
by the orchestrator.
