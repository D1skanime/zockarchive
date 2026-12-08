---
quick_id: 261208-i0l
title: Reduce the desktop Game Details Hero
status: in_progress
job_id: 261207-6d07
---

# Reduce the desktop Game Details Hero

## Context

Human UAT approved a single follow-up: make only the desktop Hero visibly
flatter, at about 300 CSS pixels. The existing mobile rule, lower independent
background surface, Hero media lifecycle, and all header, cover, action, crop,
and focus work stay unchanged.

## Plan

1. Replace the desktop Hero height range with a stable approximately 300px
   visible height while leaving the existing `sm-and-down` rule intact.
2. Keep `object-fit: cover` so static and animated Hero media remain
   proportional, accepting light vertical cropping without modifying files.
3. Keep the measured Hero boundary as the sole source for the lower background
   renderer, so it follows the shorter desktop Hero automatically.
4. Run targeted static checks, record the Root-owned browser UAT boundary, and
   commit the narrow change with its GSD summary.

## Acceptance criteria

- Desktop Hero height is approximately 300px with a renderable Hero.
- Mobile remains on its prior responsive Hero-height rule.
- The existing full-width composition, lower background boundary, soft edge,
  cross-fade, no-Hero behavior, and animated Hero support are unchanged.
