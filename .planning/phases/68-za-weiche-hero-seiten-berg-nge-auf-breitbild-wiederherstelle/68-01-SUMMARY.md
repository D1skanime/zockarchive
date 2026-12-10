---
phase: 68-za-weiche-hero-seiten-berg-nge-auf-breitbild-wiederherstelle
plan: 01
status: complete
---

# Phase 68 Plan 01 Summary

## Result

`GameHeroBanner` now keeps the qualified wide outer stage as a composition
frame, but renders image/WebM content in a centered intrinsic media frame. The
combined side and lower mask therefore follows the visible contained artwork,
not the expanded detail frame. The independent viewport-wide blurred backdrop,
focus position, reduced-motion behavior, and no-Hero collapse are unchanged.

`docs/FRONTEND_ARCHITECTURE.md` records this outer-frame versus visible-media
ownership boundary.

## Static evidence

- `cd frontend && npm run typecheck` passed.
- `trunk check frontend/src/v2/components/GameDetails/GameHeroBanner.vue docs/FRONTEND_ARCHITECTURE.md` passed.
- `cd frontend && npm run build` passed. It reported existing legacy `:deep`,
  third-party direct-eval, and chunk-size warnings only.
- No tests, browser inspection, browser harness, Docker, database, provider,
  production media, or deployment operation was performed.

## UAT notes

### New or changed

- At 3440x1308, check the 3840x1240 static Hero with focus 51.78% / 50.57%:
  the actual visible image sides fade softly and have no hard vertical edges.
- Repeat with a different aspect-ratio static Hero and an animated WebM Hero at
  3440x1440, 2560x1440, 1920x1080, 1024x768, and 390x844.
- Check focus placement, the soft lower transition into the background, and
  no-Hero behavior (no empty Hero box).
- At a matching wide viewport, check height 1299 then 1300px for a clean
  qualified-tier transition.
- Confirm tabs and header buttons remain reachable and support adverts remain
  unobstructed.

### Only refactored, must look unchanged

- The wide detail frame, navigation alignment, logo, cover, header, tab rail,
  and support rail should retain the accepted Phase 67 layout on desktop and
  mobile.
- Compare a main-versus-branch image pair for each checked desktop and mobile
  layout-only surface. The only intended visual difference is the soft edge at
  a contained Hero inside a qualified wide frame.
