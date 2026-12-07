---
phase: 62-za-heroes-kontrollierter-medienimport-und-launchbox-zuordnun
plan: "01"
subsystem: owned-media
tags: [hero, alembic, openapi]
requires: [62-00]
provides: [durable Hero role, independent Hero selection]
affects: [62-02, 62-04]
tech-stack:
  added: []
  patterns: [role-local selection, conservative migration]
key-files:
  created: [backend/alembic/versions/0157_add_owned_media_hero.py]
  modified: [backend/models/rom/_shared.py, backend/models/rom/_aggregate.py, backend/endpoints/roms/media.py]
key-decisions:
  - "No historical artwork is reclassified without durable provider-native evidence."
requirements-completed: [CONTEXT-62]
completed: 2026-12-07
---

# Phase 62 Plan 01: Hero contract summary

**Hero is a durable owned-media role with an independent selected-media reference, while background placements remain role-incompatible.**

## Accomplishments

- Added the backend Hero enum, selected Hero pointer, protected selection route, and detail content URL.
- Added a conservative cross-dialect migration and downgrade ledger that never guesses legacy artwork provenance.
- Scoped Trunk check passed for all changed backend source files.

## Deviations from Plan

### Environment limitation

`npm run generate` was attempted against the configured local development OpenAPI endpoint, but `127.0.0.1:3344` was unavailable. The generated frontend contract was deliberately not hand-edited. It remains an open, non-product-code generation step for the available development backend.

## Self-Check: PASSED

- Hero is represented by `RomOwnedMediaRole.HERO` and migration revision `0157_add_owned_media_hero` exists.
