---
quick_id: 261208-he5
title: Separate the Hero from the Game Details backdrop
status: in_progress
job_id: 261207-6d07
---

# Separate the Hero from the Game Details backdrop

## Context

Root's authenticated desktop UAT confirms that the AppLayout A/B backdrop
cross-fade works, but its fixed layers still paint above the full-width Hero.
The next accepted slice is limited to spatial separation of the Hero and the
normal Game Details backdrop. Focus handling, PDF work, media-management UX,
and all other release-closeout work remain outside this quick task.

## Plan

1. Extend the existing injected BackgroundArt layout contract so Game Details
   can set and clear a viewport start boundary for the shared A/B renderer.
   Keep its preload-safe layer switching, 0.7 second opacity transition,
   current dimming, and fallback suppression intact.
2. Measure the rendered Hero in Game Details and update that boundary on
   resize, layout changes, and scroll. Clip both art and overlay layers above
   the Hero while retaining only a small, soft overlap at its lower edge. Reset
   the boundary when the Hero is absent or the route is left.
3. Tune only the existing lower-region and Hero edge gradients so the retained
   dark treatment dissolves without a hard seam. Do not alter Hero media,
   selection, placement, rotation interval, or no-Hero layout.
4. Run the targeted static checks (typecheck, build, diff check), inspect the
   resulting change, update this quick task summary and state, then commit the
   scoped implementation. Root performs the authenticated browser UAT; mobile
   and real controller UAT remain open.

## Acceptance criteria

- With a renderable Hero, BackgroundArt A/B art and overlays begin below its
  measured lower edge, with only a small soft overlap.
- The Hero stays full width, its existing cover-side black fade remains, and
  selected background art keeps its current dimming and A/B cross-fade.
- The blue glass fallback remains suppressed for Hero Game Details and is not
  newly loaded there.
- Without a Hero, the prior background presentation is retained.
- No focus, PDF, media-management, crop, upload, or layout redesign is part of
  this change.
