---
quick_id: 261208-i0l
title: Reduce the desktop Game Details Hero
status: complete
job_id: 261207-6d07
completed: 2026-12-08
---

# Reduce the desktop Game Details Hero

## Result

The desktop renderable Hero head now has a fixed visible height of 300 CSS
pixels. The existing mobile `sm-and-down` rule remains at its prior 19rem
height. Hero media keeps the existing `object-fit: cover` behavior, so static
and animated assets remain proportional and may crop vertically without file
changes.

The measured Hero boundary continues to drive the independent lower background
area. The full-width composition, soft edge, selected-background cross-fade,
dark treatment, blue fallback suppression, no-Hero path, cover/title/actions,
and all deferred work remain unchanged.

## Evidence

- `npm run typecheck` passed.
- `npm run build` passed, retaining only existing non-fatal legacy `:deep`,
  dependency direct-eval, and chunk-size warnings.
- `git diff --check` passed.
- No test suite, browser session, provider, Docker, media mutation, merge,
  push, or release action was run.

## UAT boundary

Root must inspect the authenticated desktop route with static and animated
Heroes for an approximately 300px visible Hero and proportional media crop,
then verify that the normal lower background still starts beneath it without a
hard seam. Confirm the unchanged mobile layout separately. The Linux agent has
no access to Root's authenticated browser session, so it cannot truthfully
claim the requested desktop/mobile click-through as performed.
