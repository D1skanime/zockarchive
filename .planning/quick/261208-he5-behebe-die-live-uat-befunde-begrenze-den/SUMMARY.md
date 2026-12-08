---
quick_id: 261208-he5
title: Separate the Hero from the Game Details backdrop
status: complete
job_id: 261207-6d07
completed: 2026-12-08
---

# Separate the Hero from the Game Details backdrop

## Result

The shared AppLayout A/B renderer now accepts a route-owned viewport boundary.
Game Details measures a renderable Hero, updates that boundary on layout,
resize, and scroll, and clears it when the Hero or route is gone. Both artwork
layers and their existing readability overlays receive the same short mask, so
the normal selected background fades in only at the Hero's lower edge while its
existing preloaded opacity cross-fade continues unchanged.

The Hero, its cover-side fade, media selection, rotation interval, dimming,
fallback suppression, no-Hero presentation, and animated media path were not
changed. The lower content gradient now continues the same dark treatment
through the small overlap rather than drawing a hard seam.

## Evidence

- `npm run typecheck` passed.
- `npm run build` passed. Existing dependency warnings about legacy `:deep`,
  `vue3-pdf-app` direct eval, and chunk size remain warnings only.
- `git diff --check` passed.
- No test suite, browser automation, provider call, Docker operation, media
  mutation, deployment, merge, push, or release action was performed.

## UAT boundary

Root must inspect the authenticated Game Details route with a static Hero, an
animated Hero, and no Hero on desktop and mobile. Confirm that no selected
background motif appears above the Hero, the lower handoff has no hard line,
the original dark background treatment and A/B cross-fade remain, and the blue
glass fallback does not reappear. Real controller and mobile UAT remain open.

## Deferred by explicit prioritization

The Hero-preview focus defect, PDF work, release image evidence, restore work,
and media-management UX suggestions remain outside this one-item quick task.
