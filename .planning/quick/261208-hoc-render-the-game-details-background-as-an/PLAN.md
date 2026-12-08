---
quick_id: 261208-hoc
title: Render Game Details art below the Hero
status: in_progress
job_id: 261207-6d07
---

# Render Game Details art below the Hero

## Context

The prior Hero boundary used a mask on a viewport-sized shared backdrop. Root
clarified that this must not merely clip an already positioned image. The
selected normal background must instead start as its own full-width rendering
area below the Hero, with a small soft overlap only at the shared edge.

## Plan

1. Preserve the AppLayout A/B background owner, its image readiness behavior,
   opacity cross-fade, dimming, and fallback policy.
2. Make its Game Details boundary size and position both shared art layers and
   readability overlays as a lower viewport area. Their existing `cover`
   positioning then resolves against that lower area, while a narrow edge mask
   only softens the intentional overlap.
3. Retain the unbounded no-Hero renderer and leave Hero media, selection,
   placements, animation, crop behavior, rotation interval, focus work, PDF
   work, and media-management UX untouched.
4. Run typecheck, production build, and diff checks, record the result, and
   commit only this correction. Root performs authenticated browser UAT.

## Acceptance criteria

- A Hero produces no normal-background motif above the Hero and no hard seam.
- The lower background is independently positioned rather than a clipped
  viewport image, while keeping the current dark treatment and A/B cross-fade.
- No Hero keeps the existing unbounded background presentation.
