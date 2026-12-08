---
quick_id: 261208-hoc
title: Render Game Details art below the Hero
status: complete
job_id: 261207-6d07
completed: 2026-12-08
---

# Render Game Details art below the Hero

## Result

The bounded BackgroundArt mode now positions both shared A/B art layers and
their readability overlays as a lower fixed render area. The selected image
therefore resolves its existing `cover` size and position inside the area below
the measured Hero, rather than being clipped from a full-viewport image. A
40px top mask only dissolves the intended small overlap.

The A/B ownership, preloaded opacity cross-fade, current dark treatment, Hero
media and black cover fade, selection and placement paths, fallback suppression,
no-Hero renderer, and animation behavior remain unchanged. No deferred focus,
PDF, media-management, crop, or layout work was included.

## Evidence

- `npm run typecheck` passed.
- `npm run build` passed. Existing legacy `:deep`, dependency direct-eval, and
  chunk-size warnings remain non-fatal pre-existing warnings.
- `git diff --check` passed.
- No test suite, browser session, provider, Docker, media mutation, merge,
  push, or release action was run.

## UAT boundary

Root must inspect the authenticated detail route with static and animated Hero
media, a selected normal background, and no Hero. Check the full-width Hero,
absence of normal art above it, a small soft lower overlap without a seam, the
unchanged dark treatment, and the continuing background cross-fade. Root owns
desktop and mobile live UAT; controller hardware is not covered here.
