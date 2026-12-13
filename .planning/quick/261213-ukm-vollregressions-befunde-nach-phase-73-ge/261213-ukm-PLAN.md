---
quick_id: 261213-ukm
job_id: 261213-26a4
title: Repair post-Phase-73 regression contracts
status: planned
tasks: 3
---

# Quick Task 261213-ukm: Repair Post-Phase-73 Regression Contracts

## Scope

Correct only the reported new typecheck and unit-test failures. The approved
product behavior is unchanged: this task updates test fixtures, source
inventory assertions, Storybook inventory metadata, and locale contract hashes
to the accepted Phase 73 structure.

## Tasks

### 1. Repair typed test and Storybook fixtures

- **Files:** overview-data test, OverviewMetadataGroups story, composition
  inventory.
- **Action:** Mark intentionally partial fixture objects through `unknown` and
  register the new composed story in the existing inventory.
- **Verify:** targeted frontend typecheck.
- **Done:** No unsupported fixture cast or unregistered story path remains.

### 2. Rebase direct regression contracts onto the extracted owners

- **Files:** AgeRatingBadges, OverviewTab, GameDetails, and source-mutation
  tests.
- **Action:** Preserve each assertion's intent while pointing it at
  OverviewMetadataGroups, useGameDetailsOverviewData, and their real runtime
  dependencies after the accepted extraction.
- **Verify:** run only reported failing test files.
- **Done:** Tests still assert accessibility, grouping, media ownership, and
  metadata behavior rather than source-file placement from before extraction.

### 3. Approve the accepted locale additions in the integrity contract

- **Files:** `project-locales.test.ts`, quick summary, STATE.
- **Action:** Update only the `rom` hashes affected by approved Hero-Bild and
  Titellogo localization changes.
- **Verify:** run the reported locale integrity test file and diff check.
- **Done:** All reported open frontend unit and typecheck failures are green.
