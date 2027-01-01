---
phase: 94-za-reversible-correction-of-misclassified-collection-entries
plan: "02"
subsystem: catalog
tags: [visibility, safety]
requires: [94-01]
provides: [dormant visibility boundary]
affects: [catalog reads]
tech-stack:
  added: []
  patterns: [SQL predicate, explicit physical reads, fail-closed guard]
key-files:
  created: [backend/handler/database/catalog_visibility.py]
  modified: [backend/handler/database/roms_core.py, backend/handler/database/roms_query_filters.py, backend/handler/database/roms_query_results.py, docs/BACKEND_ARCHITECTURE.md]
key-decisions:
  - No suppression is available; coverage guard always rejects it.
  - Shared hydration decorators also serve writes and are not a public visibility boundary.
completed: 2026-12-31
---

# Phase 94 Plan 02: Dormant catalog visibility summary

The public list query base and direct ROM ID readers now apply a shared SQL
predicate that admits all rows. Filesystem identity scan lookups explicitly
retain physical access. No suppression mechanism or data mutation was added.

## Verification

- Scoped `trunk check` passed for the four changed Python modules; commit hooks
  also passed. `git diff --check` and Python `compileall` for handler and model
  modules passed.
- A temporary SQLite probe invoked `get_rom`, `get_rom_simple`,
  `get_roms_by_ids` and `get_roms_query` with their normal decorators and a
  supplied session. Default admitted IDs 1 and 2; an injected synthetic
  predicate excluded ID 1; the coverage guard raised. Session scalar methods
  were replaced with ID-only projections against a synthetic table. The probe
  does not establish full hydration, route authorization, or production DB
  behavior. Probe: `$TMPDIR/za94_visibility_probe.py` (temporary).
- HTTP list/search/count, collections, downloads, assets, scan reads and cache
  behavior were not exercised. They remain unsupported for suppression;
  existing predicate call sites also require complete integration verification.
  No permanent tests or browser checks were created or run.

## Deviations from plan

The inventory identified independent readers that cannot safely be treated as
covered without expanding this plan substantially. Rather than claim coverage,
the guard unconditionally rejects suppression and the uncovered paths are
listed in `94-BOUNDARIES.md`. The guard is a contract for the later correction,
not an enforcement hook in an existing suppression workflow: none exists.
No full public endpoint or scanner verification was possible in this probe.

## Self-Check: PASSED

Implementation commit `f942a4c13` exists and all named source files exist.
