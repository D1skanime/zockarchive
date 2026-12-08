---
id: 261208-j27
title: Refine approved Hero head layout
status: in_progress
---

# Refine approved Hero head layout

## Scope

Implement the human-approved desktop Hero-head arrangement only: preserve the
current cover size, let it overlap the lower Hero edge modestly, move existing
actions lower, and keep previous/next navigation at the content edge.

## Steps

1. Let the desktop Hero head expose the cover's small lower overlap while its
   banner remains clipped; reserve only the necessary tab clearance.
2. Use the existing header and PrevNextNav to align the navigation group with
   the header's content edge and shift the existing action ribbon lower.
3. Preserve mobile non-overlap behavior and run typecheck/build only.

## Acceptance criteria

- Desktop cover keeps its current 180px footprint and has a 24-32px lower
  Hero overlap with a subtle contour and shadow.
- Existing actions remain visible below title/logo, while previous/next stays
  keyboard-accessible at the right content edge.
- Hero remains 300px, background shell geometry remains unaffected, and
  mobile/no-Hero behavior stays intact.
