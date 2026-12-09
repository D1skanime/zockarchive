---
phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen
plan: "04"
subsystem: v2-game-details
tags: [vue, responsive-layout, hero, navigation]
requires: [66-02, 66-03]
provides:
  - "Shared desktop grid for cover/support and tab/panel columns"
  - "Hero-safe page-art start and route-aware navigation glass"
affects: [game-details, game-details-background, app-navigation]
tech-stack:
  added: []
  patterns:
    - "The detail lower grid is the shared boundary for cover support, tabs, panel, and page-art continuation."
key-files:
  created:
    - frontend/src/v2/components/GameDetails/GameDetailTabRow.vue
    - frontend/src/v2/components/GameDetails/GameDetailSupportColumn.vue
  modified:
    - frontend/src/v2/components/GameDetails/GameHeader.vue
    - frontend/src/v2/components/GameDetails/GameHeroHead.vue
    - frontend/src/v2/components/GameDetails/useGameDetailsBackground.ts
    - frontend/src/v2/components/AppShell/AppNav.vue
    - frontend/src/v2/views/GameDetails.vue
    - frontend/src/v2/views/gameDetails.css
key-decisions:
  - "The lower grid, rather than an overlapping Hero wrapper, defines the physical stage-to-page boundary."
  - "Existing metrics components remain their single mutation owner in the support rail."
metrics:
  tasks_completed: 2
  tests_run: 0
  browser_checks: 0
---

# Phase 66 Plan 04: Detail Grid and Visual Layer Summary

Game Details now keeps its desktop cover/support rail and its tab/panel column on one shared grid while Hero artwork, selected page art, and navigation no longer compete through viewport trapping or negative overlaps.

## Completed Work

- Added `GameDetailTabRow` as the single owner of tab navigation, its separator, and previous/next navigation outside Hero artwork. At tight desktop widths its navigation labels collapse while the accessible button labels remain intact.
- Added `GameDetailSupportColumn` to reuse the existing metrics mutation UI, HLTB data, and related-game presentation below the desktop cover. Mobile keeps the established Status-based metric access and retains the informational support stack before tabs.
- Removed previous/next and desktop rating pills from the Hero header, leaving the header as title, metadata, versions, and primary actions with one local radial contrast field.
- Replaced the fixed detail viewport, Hero-only negative offsets, and lower section gradients with a shared `var(--r-cover-w) minmax(0, 1fr)` grid.
- Made the lower grid the measured background-art start for both Hero and no-Hero pages, so selected page art begins below the stage instead of sharing the Hero canvas.
- Added an always-present, token-based glass treatment only for the game-detail navigation route. Other routes keep their existing transparent-until-scroll behavior.

## Actual Causes Removed

- The fixed viewport shell and Hero-only negative margins trapped the tab panel and made the lower boundary move independently of the head.
- A second lower-section gradient and the former Hero overlap created a visible horizontal dark band.
- The separate full-width lower wrapper did not share the cover/head grid, causing the desktop vertical seam at the cover-column edge.
- The header's Hero-specific backdrop and the Hero stage now resolve to one local header contrast field rather than stacked wide backdrops.

## Deviations from Plan

None. The existing overview still presents its full related-game and HLTB sections as part of that tab's data surface; the new support rail provides the requested compact, persistent left-column presentation without changing those feature owners.

## Verification

- `git diff --check` passed for all Plan 66-04 product files before each task commit.
- Pre-commit formatting and Trunk checks passed for both task commits.
- No test suite, new test, Storybook, browser inspection, Docker, provider request, typecheck, lint command, or build was run, in accordance with the pre-UAT boundary.

## Task Commits

1. `58a444ddb` `feat(66-04): Detailspalten und Reiterleiste anordnen`
2. `ed3c6c2da` `fix(66-04): Heldenkopf und Hintergrundebenen vereinheitlichen`

## Abweichungen vom Zielbild

- The persistent left rail reuses the existing related-game component, which only has resolved similar-library entries. Expanded DLC, expansion, remake, and remaster groups remain in the Overview tab because moving their distinct data contract would require changing a non-Plan-04 feature owner.

## Self-Check: PASSED

- Both feature composites exist at their planned paths.
- Commits `58a444ddb` and `ed3c6c2da` exist on `ki/za-261209-ffff`.
- The committed product diff has no whitespace errors.
