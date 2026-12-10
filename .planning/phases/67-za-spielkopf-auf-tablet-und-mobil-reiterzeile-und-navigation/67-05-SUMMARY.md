---
phase: 67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
plan: "05"
subsystem: game-details
tags: [responsive-layout, logo-geometry, screenshots, architecture, uat]
dependency_graph:
  requires: [67-02, 67-03, 67-04]
  provides: [css-bounded-logo-frames, scaled-stacked-covers, wide-screenshot-grid, uat-matrix]
  affects: [game-details, app-navigation]
tech_stack:
  added: []
  patterns: [page-local-css-aliases, fixed-css-logo-frames, human-dom-measurement]
key_files:
  created:
    - .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation/67-05-SUMMARY.md
  modified:
    - frontend/src/v2/components/GameDetails/CoverColumn.vue
    - frontend/src/v2/components/GameDetails/GameHeader.vue
    - frontend/src/v2/components/GameDetails/ScreenshotsTab.vue
    - docs/FRONTEND_ARCHITECTURE.md
decisions:
  - "Logo artwork remains bounded by CSS frames and inherits only the Game Details local scale token."
  - "The fourth overview screenshot column is limited to the height-qualified wide Game Details scope."
metrics:
  validation: [typecheck, scoped-trunk, production-build]
  browser_measurements: pending-human-uat
  completed: 2026-12-10
---

# Phase 67 Plan 05: CSS logo containment and UAT handoff Summary

Game Details now applies the existing page-local scale aliases to fixed Hero and no-Hero logo frames, exact stacked cover bands, and wide-tier screenshot capacity without JavaScript geometry measurement.

## Completed Work

- `CoverColumn` uses the local cover and Hero-logo aliases. The `detail-stacked` band centers a maximum 320 by 90px logo frame, uses a 240px cover at portrait-tablet sizes and a 195px cover on `xs`, and keeps arbitrary logo artwork contained and bottom-aligned.
- `GameHeader` uses local no-Hero logo aliases and the same centered 320 by 90px stacked frame contract.
- `ScreenshotsTab` uses four overview columns only inside the height-qualified wide Game Details scope.
- `FRONTEND_ARCHITECTURE.md` now records the ownership boundaries for AppNav, Game Details, Hero composition, logo frames, the tab row, and neighbour navigation.

## Static Validation

- `cd frontend && npm run typecheck` passed.
- `trunk check frontend/src/v2/components/GameDetails/CoverColumn.vue frontend/src/v2/components/GameDetails/GameHeader.vue frontend/src/v2/components/GameDetails/ScreenshotsTab.vue docs/FRONTEND_ARCHITECTURE.md` passed. Trunk applied its normal formatting correction to one wrapped CSS selector and then rechecked all four files successfully.
- `cd frontend && npm run build` passed.
- The build emitted pre-existing warnings for legacy `:deep` selectors, large chunks, and a third-party `vue3-pdf-app` direct `eval`. This plan did not modify those sources.

No tests, Stories, browser automation, screenshots, browser/UAT harnesses, provider calls, Docker, or library data actions were performed.

## Human UAT DOM Soll/Ist Matrix

This is intentionally a human Dev-browser measurement template. Every **Ist** field is pending; no browser values, screenshots, or visual acceptance are claimed by this plan. Measure with `getBoundingClientRect()` and record the actual values before acceptance.

| ID | Viewport | Hero | Logo variant | Soll geometry | Ist |
| --- | --- | --- | --- | --- | --- |
| 1 | 1366x768 | yes | Diablo tall 1777 | cover 270px, Hero frame 270x110px | pending |
| 2 | 1366x768 | yes | Diablo wide 1781 | cover 270px, Hero frame 270x110px | pending |
| 3 | 1366x768 | no | Diablo tall 1777 | cover 270px, header frame 440x110px | pending |
| 4 | 1366x768 | no | Diablo wide 1781 | cover 270px, header frame 440x110px | pending |
| 5 | 1920x1080 | yes | Diablo tall 1777 | cover 270px, Hero frame 270x110px | pending |
| 6 | 1920x1080 | yes | Diablo wide 1781 | cover 270px, Hero frame 270x110px | pending |
| 7 | 1920x1080 | no | Diablo tall 1777 | cover 270px, header frame 440x110px | pending |
| 8 | 1920x1080 | no | Diablo wide 1781 | cover 270px, header frame 440x110px | pending |
| 9 | 2560x1440 | yes | Diablo tall 1777 | scale 1.2, Hero 2400x648px, cover 324px, Hero frame 324x132px | pending |
| 10 | 2560x1440 | yes | Diablo wide 1781 | scale 1.2, Hero 2400x648px, cover 324px, Hero frame 324x132px | pending |
| 11 | 2560x1440 | no | Diablo tall 1777 | scale 1.2, cover 324px, header frame 528x132px | pending |
| 12 | 2560x1440 | no | Diablo wide 1781 | scale 1.2, cover 324px, header frame 528x132px | pending |
| 13 | 3440x1440 | yes | Diablo tall 1777 | scale 1.7, Hero 3400x648px, cover 459px, Hero frame 459x187px | pending |
| 14 | 3440x1440 | yes | Diablo wide 1781 | scale 1.7, Hero 3400x648px, cover 459px, Hero frame 459x187px | pending |
| 15 | 3440x1440 | no | Diablo tall 1777 | scale 1.7, cover 459px, header frame 748x187px | pending |
| 16 | 3440x1440 | no | Diablo wide 1781 | scale 1.7, cover 459px, header frame 748x187px | pending |
| 17 | 1024x768 | yes | Diablo tall 1777 | cover 220px, Hero frame 220x90px | pending |
| 18 | 1024x768 | yes | Diablo wide 1781 | cover 220px, Hero frame 220x90px | pending |
| 19 | 1024x768 | no | Diablo tall 1777 | cover 220px, header logo remains bounded | pending |
| 20 | 1024x768 | no | Diablo wide 1781 | cover 220px, header logo remains bounded | pending |
| 21 | 768x1024 | yes | Diablo tall 1777 | cover 240px, centered Hero frame max 320x90px | pending |
| 22 | 768x1024 | yes | Diablo wide 1781 | cover 240px, centered Hero frame max 320x90px | pending |
| 23 | 768x1024 | no | Diablo tall 1777 | cover 240px, centered header frame max 320x90px | pending |
| 24 | 768x1024 | no | Diablo wide 1781 | cover 240px, centered header frame max 320x90px | pending |
| 25 | 390x844 | yes | Diablo tall 1777 | cover 195px, centered Hero frame max 320x90px | pending |
| 26 | 390x844 | yes | Diablo wide 1781 | cover 195px, centered Hero frame max 320x90px | pending |
| 27 | 390x844 | no | Diablo tall 1777 | cover 195px, centered header frame max 320x90px | pending |
| 28 | 390x844 | no | Diablo wide 1781 | cover 195px, centered header frame max 320x90px | pending |

For each matrix row, record: Hero width and height, cover width, logo-frame width and height, logo top distance from navigation, logo-to-cover distance, no-logo cover top, content-frame width, overview body font size, tab-row position, neighbour presentation and position, and `document.documentElement.scrollWidth === window.innerWidth`. The Hero-logo frame starts 16px below navigation and the cover starts 14px below that frame. The no-logo cover starts 24px below navigation. Body copy is 14.5px at scale 1, approximately 17px at 1.2, and approximately 24px at 1.7. Any observed deviation above 4px requires a reason here under `## Observed Deviations`; none is asserted before UAT.

## Required Route and Interaction Checks

- New or changed: verify Hero and no-Hero logo containment, the 220px/240px/195px cover bands, the four-column wide overview gallery, horizontally reachable tabs, and usable previous/next controls on Game Details.
- Unchanged appearance: at 2560x1440 and 3440x1440, verify the centered AppNav frame aligns with Home, Platform, Collection, Search, Settings, and Game Details. The navigation strip stays viewport-wide while only its inner content frame expands.
- Confirm every tab is reachable, neighbour controls work at both boundaries, no logo overlaps the cover or navigation, and no page produces horizontal overflow.

## Observed Deviations

None recorded. Browser measurements are pending human Dev-browser UAT.

## Deviations from Plan

None. The existing local-scale and responsive capability contract was consumed without adding JavaScript measurement, data/API changes, or a new primitive.

## Known Stubs

None.

## Self-Check: PASSED

- The three production component files and architecture documentation exist in the task commit.
- This summary records static checks separately from pending browser UAT evidence.
