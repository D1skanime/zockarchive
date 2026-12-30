---
phase: 93
plan: "02"
subsystem: scan
tags: [storage, decisions, audit]
requires: [mapping-read-context, inventory-evidence]
provides: [local-folder-decisions]
affects: [hierarchical-inventory, scan-review]
tech-stack:
  added: []
  patterns: [mapping-bound-decisions, serialized-mutations]
key-files:
  created: [backend/models/scan_folder_decision.py, backend/handler/scan_folder_decisions.py, backend/alembic/versions/0200_scan_folder_decisions.py]
  modified: [backend/models/__init__.py, docs/BACKEND_ARCHITECTURE.md]
key-decisions:
  - Folder choices remain local and require fresh complete versioned evidence for reuse.
metrics:
  completed: 2026-12-30
---

# Phase 93 Plan 02: Local Folder Decisions Summary

Mapping-bound structural choices persist with an operator audit and are reusable
only when complete evidence still matches the classifier and fingerprint.

## Delivery and verification

- Commit `11dbc0856` adds decision and audit models, the persistence service,
  migration and domain documentation. Mutations serialize on the mapping row;
  an unchanged confirmation does not create another audit event.
- Scoped Trunk, Python 3.13 compilation and `git diff --check` passed.
- The migration upgraded and downgraded an isolated in-memory SQLite database.
  Static revision analysis identified `0199_catalog_evidence_pages` as the
  previous sole head. The Alembic heads command could not run without the
  application runtime configuration; no Dev database was touched.
- No new tests, suite, NAS, external service, browser or deployment were used.

## Integration and limitations

`get_folder_decision` returns a choice only for matching complete
`InventoryEvidence`; `save_folder_decision` accepts collection, single_game or
revoked with an actor. Callers must enforce existing permissions and supply fresh
complete evidence. The service is not yet connected to the scan or review UI.
Concurrent transactions on MariaDB/PostgreSQL and end-to-end reuse were not
verified. The phase orchestrator owns the wave report and Storybook count.

## Deviations from Plan

The planned revision number was already occupied. Migration 0200 follows the
actual previous head. Tasks were committed together because the service, schema,
and migration form one atomic persistence contract.

## Self-Check: PASSED

The created files and implementation commit were confirmed in the checkout.
