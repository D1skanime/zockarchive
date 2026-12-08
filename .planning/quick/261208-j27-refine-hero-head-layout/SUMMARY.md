---
id: 261208-j27
title: Refine approved Hero head layout
status: complete
---

# Refine approved Hero head layout

## Delivered

- Preserved the compact desktop cover footprint and added a 28px lower-Hero
  overlap, subtle dark contour, and shadow. The Hero banner stays 300px high
  while only the cover may extend beyond it.
- Reserved the matching small tab clearance only while a renderable Hero is
  active. Mobile resets the overlap so its existing stacked layout cannot clip
  or overlap content.
- Expanded the existing Hero header to the shared content edge, leaving the
  existing PrevNextNav at that right edge and moving the existing action ribbon
  slightly lower without adding buttons or changing action behavior.
- Updated the frontend architecture documentation.

## Verification

- `npm run typecheck` passed.
- `npm run build` passed, including service-worker generation. Existing legacy
  `:deep`, `vue3-pdf-app` eval, and chunk-size warnings remain unchanged.
- `git diff --check` passed. No tests or test suites were added or run before
  Live UAT.

## UAT boundary

The authenticated browser remains Root-owned and unavailable to this Linux
agent. Root must check `/rom/25?tab=overview`: the desktop cover overlaps the
Hero edge without covering tabs, title/logo and actions are visible, and
previous/next align to the right content edge. On mobile, verify no overlap or
clipping. Also retain the previously corrected lower background and shell
geometry.
