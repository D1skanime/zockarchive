---
phase: 94-za-reversible-correction-of-misclassified-collection-entries
plan: "06"
subsystem: database
tags: [catalog, media, concurrency]
requires: ["94-05"]
provides: ["partial screenshot and component note writer participation"]
affects: ["94-07"]
tech-stack:
  added: []
  patterns: ["transaction-owned parent lock"]
key-files:
  modified: ["backend/handler/database/screenshots_handler.py", "backend/handler/database/roms_components_notes.py", "docs/BACKEND_ARCHITECTURE.md"]
key-decisions:
  - "Unproven asset and media writers remain correction blockers."
completed: 2026-12-31
---

# Phase 94 Plan 06: Partial media and component writer participation

Commit `c7b9f7084` makes component note mutations, explicit-owner new screenshot
insertion and missing-screenshot marking acquire the cooperating ROM lock.
Existing parent-owned media helpers already lock the ROM; their broader
filesystem and cleanup lifecycle remains unverified. The coverage guard stays
closed, so none of these partial locks enables correction.

## Evidence

A disposable PostgreSQL 16 container and synthetic tables were used with the
actual decorated `add_screenshot`, `update_pc_component_note`, and
`delete_pc_component_note` entry points. Each waited against the held fence and
timed out after 300 ms, then completed after both holder commit and rollback.
The inserted screenshot was flushed; the component resolver returned no
component, so this does not prove populated note writes. The script is
`$TMPDIR/za94-wave6-probe.py`; the container was stopped. Compileall for
backend handlers and endpoints, scoped Trunk and `git diff --check` passed.
No permanent tests, browser, external service, real catalog or NAS were used.

## Deviations from Plan

The planned complete media, asset and component coverage and its verification
are not achieved. Note creation, screenshot missing-marking, populated component
mutations, screenshot update/delete and existing-ID merge, Save/State and
backups, provider and component media, cleanup, filesystem publication and
reassignment are unverified or unprotected. MariaDB, MySQL, earlier snapshots,
full schema and lock ordering with pre-existing caller locks remain open.
These paths block future correction. Details and concrete writers are in
`94-BOUNDARIES.md`; the results are not a full relationship or regression proof.

## Self-Check: PASSED

The changed modules, architecture and boundary inventory exist; commit
`c7b9f7084` exists. The orchestrator owns wave reporting and Storybook counting.
