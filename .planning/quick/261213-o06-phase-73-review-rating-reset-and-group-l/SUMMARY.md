---
id: 261213-o06
status: complete
subsystem: ui
tags: [vue, game-details, metadata, review-fix]
requires:
  - phase: 73
    provides: Overview metadata groups and age-rating disclosure
provides:
  - ROM-scoped initial state for supplemental age ratings
  - Accurate localized heading for the company, franchise, and collection group
affects: [game-details-overview]
key-files:
  modified:
    - frontend/src/v2/components/GameDetails/AgeRatingBadges.vue
    - frontend/src/v2/components/GameDetails/OverviewTab.vue
decisions:
  - "Reset only disclosure state on ROM identity changes."
  - "Compose the group title from existing company, franchise, and collection labels."
duration: 5min
completed: 2026-12-13
---

# Phase 73 Review Fix: Rating Reset and Group Label Summary

Supplemental age ratings now start collapsed for every ROM, and the Overview
metadata group accurately names its company, franchise, and collection content.

## Accomplishments

- Watches `rom.id` to reset only the age-rating disclosure state after ROM navigation.
- Uses existing localized labels for companies, franchises, and collections.
- Preserves the existing per-role `InfoGrid` labels, data flow, source order, and locale catalogs.

## Verification

- `npm run typecheck` passed in `frontend/`.
- `git diff --check` passed.
- No tests, browser, services, build, locale, or runtime actions ran, as required.

## Task Commit

- `5722282ef` `fix(phase-73): Review-Funde in der Übersicht korrigieren`

## Decomposition Review

`OverviewTab.vue` remains 774 lines and owns the full Overview composition.
This review fix changes two local expressions only. Extracting the metadata
groups here would broaden the correction before UAT and add presentation
interfaces without reducing a coherent responsibility. The focused follow-up
boundary is the four metadata-group blocks and their group-presence predicates.

## Documentation

No architecture document changed: component ownership and data flow are
unchanged. This summary records the new ROM-change disclosure invariant.

## Deviations from Plan

None, the plan executed exactly as written.

## Self-Check: PASSED

- Both modified components and this quick-task artifact exist.
- Commit `5722282ef` exists in git history.
