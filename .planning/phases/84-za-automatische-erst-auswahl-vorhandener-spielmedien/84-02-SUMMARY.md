---
phase: 84-za-automatische-erst-auswahl-vorhandener-spielmedien
plan: 02
subsystem: metadata
tags: [owned-media, scan, manual-match, deterministic-selection]
requires:
  - phase: 84-01
    provides: Durable per-role selection intent
provides:
  - Deterministic bounded existing-catalog selection after first identity confirmation
affects: [scan, manual-match, provider-media]
tech-stack:
  added: []
  patterns: [post-publication initial selection]
key-files:
  created: [backend/handler/metadata/owned_media_initialization.py]
  modified: [backend/handler/database/roms_media_placements.py, backend/handler/scan_metadata_finalize.py, backend/endpoints/roms/manual_match.py]
key-decisions:
  - "Selection runs after catalog publication, never as a media fetch trigger."
requirements-completed: [ZA-MEDIA-AUTO-84-SELECTION, ZA-MEDIA-AUTO-84-LIFECYCLE]
---

# Phase 84 Plan 02: First-identity selection summary

**First confirmed scan or manual identity now activates only bounded eligible existing owned media.**

## Accomplishments

- Added deterministic Hero, Logo, screenshot-only Overview and mixed Background candidate selection.
- Excluded inactive, suppressed and pathless catalog rows; selections are capped at five and duplicate-free within a surface.
- Carried explicit before/after identity evidence through scan publication and retained manual-match error behavior.

## Task Commits

1. Task 1, implement policy: `ce98fa5ef`
2. Task 2, gate lifecycle integration: `7e0e8f102`

## Verification

- Affected backend modules compiled with a temporary bytecode cache.
- No tests, browser automation, provider calls, database mutation or deployment occurred.

## Deviations from Plan

### Auto-fixed Issues

1. [Rule 3, lifecycle ordering] The scan finalizer runs before owned-media publication.
   - The confirmed transition flag is created there and consumed after existing publication in `scan_rom_identification.py`, so selection can use only durable catalog rows.

## Self-Check: PASSED

