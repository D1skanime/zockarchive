---
phase: 84-za-automatische-erst-auswahl-vorhandener-spielmedien
plan: 01
subsystem: database
tags: [sqlalchemy, alembic, owned-media, intent]
requires:
  - phase: 83
    provides: Existing catalog lifecycle and Dev handoff
provides:
  - Per-role durable automatic or manual media-selection intent
affects: [owned-media, media-placement, scan]
tech-stack:
  added: []
  patterns: [locked per-role selection intent]
key-files:
  created: [backend/alembic/versions/0170_owned_media_initialization_state.py]
  modified: [backend/models/rom/_owned_media.py, backend/handler/database/roms_media_placements.py]
key-decisions:
  - "A state-row absence remains legacy unknown; no historical pointer is inferred."
requirements-completed: [ZA-MEDIA-AUTO-84-INTENT]
---

# Phase 84 Plan 01: Durable selection intent summary

**Per-role state preserves automatic initialization separately from a manual selection or deliberate clear.**

## Accomplishments

- Added an additive, cross-dialect selection-state relation keyed by ROM and display role.
- Loaded state with the existing locked media aggregate and made current manual setters claim only their own role.
- Added no backfill, inventory change, endpoint, test, runtime-data or provider operation.

## Task Commits

1. Task 1, persist provenance: `567e264b6`
2. Task 2, record manual intent: `179f1dc35`

## Verification

- Backend model, migration and placement modules compiled with a temporary bytecode cache.
- No tests were added or executed before Live UAT.

## Deviations from Plan

None. The locked aggregate loader was updated as required to make the new relation available at the existing setter boundary.

## Self-Check: PASSED

