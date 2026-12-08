---
phase: quick-261208-g2u
plan: 261208-g2u
subsystem: ui
tags: [vue, v2, game-details, hero, background-art]
requires:
  - phase: 62-za-heroes-kontrollierter-medienimport-und-launchbox-zuordnun
    provides: owned Hero and selected-background media lifecycle
provides:
  - full-width Game Details Hero stage with the existing cover renderer
  - route-scoped suppression of the ZA Glass fallback during a renderable Hero
affects: [GameDetails, BackgroundArt, responsive-layout, media]
tech-stack:
  added: []
  patterns: [layout-owned BackgroundArt fallback suppression]
key-files:
  created: [.planning/quick/261208-g2u-korrigiere-die-live-beanstandete-hero-un/SUMMARY.md]
  modified:
    - frontend/src/v2/components/GameDetails/useGameDetailsBackground.ts
    - frontend/src/v2/components/AppShell/BackgroundArt.vue
    - frontend/src/v2/views/GameDetails.vue
    - frontend/src/v2/views/gameDetails.css
    - docs/FRONTEND_ARCHITECTURE.md
key-decisions:
  - "Keep selected background rotation in the global two-layer BackgroundArt renderer during a renderable Hero."
  - "Suppress the ZA Glass fallback only for an active renderable Game Details Hero, including its inactive cross-fade layer."
patterns-established:
  - "Route-scoped background behavior is injected through AppLayout and defaults to the existing policy for every other consumer."
requirements-completed: []
duration: 20min
completed: 2026-12-08
---

# Quick 261208-g2u: Game Details Hero and background lifecycle summary

**The Game Details Hero and existing cover now share one full-width stage while selected art remains in the global 0.7-second BackgroundArt cross-fade without Hero-time ZA Glass animation.**

## Accomplishments

- Reworked the Game Details hierarchy into a page-width Hero stage and page-width lower continuation with contained gutters, a token-based transparent overlap, and mobile grid rules.
- Kept owned selected-background rotation in the shared two-layer BackgroundArt renderer instead of swapping a local lower-background image.
- Added a default-off, route-scoped fallback-suppression contract so neither empty A/B cross-fade layer applies the animated ZA Glass background while an active Hero is renderable.
- Documented the Hero, no-Hero, cleanup, and global-background ownership boundary in the frontend architecture guide.

## Verification

- `npm run typecheck` passed.
- `npm run build` passed. It retained existing Lightning CSS `:deep` warnings, the bundled PDF dependency's direct-`eval` warning, and existing chunk-size warnings.
- `git diff --check` passed.
- Confirmed the unchanged global `BackgroundArt` image transition remains `opacity 0.7s ease` and `BACKGROUND_ROTATION_MS` remains `10_000`.
- Existing services at `http://127.0.0.1:3100/` and `http://127.0.0.1:3000/` returned HTTP 200.

## Browser Evidence

No desktop or mobile browser-flow observation was recorded. The execution environment exposes no browser-control capability, and the approved quick plan prohibits browser automation. The two existing HTTP endpoints were reachable, but that does not establish visual or interaction behavior. Static Hero, animated Hero, reduced-motion, failed-Hero, gallery, and settings flows remain for live browser UAT.

## Files Modified

- `frontend/src/v2/layouts/AppLayout.vue` and `frontend/src/v2/composables/useBackgroundArt/index.ts` - provide the route-scoped fallback-suppression setter.
- `frontend/src/v2/components/AppShell/BackgroundArt.vue` - omit ZA Glass from both empty cross-fade layers only while suppression is active.
- `frontend/src/v2/components/GameDetails/useGameDetailsBackground.ts` - retain the global selected-art rotation throughout a renderable Hero lifecycle.
- `frontend/src/v2/views/GameDetails.vue`, `frontend/src/v2/views/gameDetails.css`, `frontend/src/v2/components/GameDetails/GameHeroHead.vue`, and `frontend/src/v2/components/GameDetails/GameHeader.vue` - compose the full-width responsive Hero stage and lower continuation.
- `docs/FRONTEND_ARCHITECTURE.md` - describe the current ownership and cleanup contract.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Compatibility] Defaulted the new BackgroundArt prop to the existing fallback behavior.**
- **Found during:** Typecheck verification.
- **Issue:** Existing component mounts did not supply the newly added fallback-suppression prop.
- **Fix:** Made `suppressFallback` optional with a `false` default.
- **Verification:** `npm run typecheck` passed.

## Known Stubs

None.

## Next Steps

Live browser UAT is required before visual acceptance. It must cover the desktop and mobile scenarios listed in PLAN.md, including a no-Hero route and a route transition back to gallery/settings.

## Self-Check: PASSED

- All listed implementation and documentation files exist.
- No tests, test files, browser automation, provider requests, Docker actions, runtime data mutations, push, merge, or deployment were performed.
